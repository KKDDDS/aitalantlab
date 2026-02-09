
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import SystemMessage
from server.workflow.state import HealthState
from server.retrieval.retriever import retrieve_health_info
from server.workflow.http_client import http_client
import os
import json

class TrackerAgent:
    def __init__(self):
        self.llm = AzureChatOpenAI(
            azure_deployment=os.getenv("AOAI_DEPLOY_GPT4O"),
            openai_api_version="2024-05-01-preview",
            temperature=0.5,
            azure_endpoint=os.getenv("AOAI_ENDPOINT"),
            api_key=os.getenv("AOAI_API_KEY"),
            http_client=http_client,
        )

    def run(self, state: HealthState) -> HealthState:
        feedback = state.get("feedback", "")
        current_plan = state.get("health_plan", {})
        
        # 1. Analyze Feedback with RAG
        # Search for advice related to the user's specific feedback (e.g., "ate pizza", "missed workout")
        context = retrieve_health_info(f"Health advice for: {feedback}")
        
        # 2. Prompt Engineering
        # Chain-of-Thought & Structured Output via Prompt
        from datetime import datetime
        today = datetime.now().strftime("%Y-%m-%d")

        system_prompt = f"""
        당신은 헬스 트래커 AI입니다.
        사용자 피드백: "{feedback}"
        현재 플랜 컨텍스트: {json.dumps(current_plan, ensure_ascii=False)}
        오늘 날짜: {today}
        관련 지식: {context}
        
        지침:
        1. 규정 준수 분석: 사용자가 계획을 잘 따랐나요?
        2. 조정 필요 여부 확인:
           - 사용자가 부상, 아픔, 바쁨 등을 언급하면 특정 날짜의 스케줄을 수정하세요 (예: "하체" -> "휴식" 또는 "스트레칭").
           - 날짜를 바꾸고 싶다면 날짜/운동 부위를 업데이트하세요.
        3. 구체적이고 공감하는 피드백을 한국어로 제공하세요.
        4. **모든 출력은 한국어로 작성해야 합니다.**
        
        출력 형식:
        유효한 JSON 객체 문자열을 반환하세요:
        {{
            "feedback_message": "사용자에게 보낼 대화형 응답 (한국어)...",
            "updated_schedule": [ ... 수정 사항이 반영된 전체 스케줄 리스트 ... ],
            "needs_plan_update": boolean
        }}
        """
        
        messages = [SystemMessage(content=system_prompt)] + state["messages"]
        
        # 3. Generate Response (with Retries)
        max_retries = 3
        
        for attempt in range(max_retries):
            try:
                response = self.llm.invoke(messages)
                content = response.content
                
                analysis = {}
                # Cleanup
                clean_content = content.replace("```json", "").replace("```", "").strip()
                analysis = json.loads(clean_content)
                
                # Clean up response for chat
                response.content = analysis.get("feedback_message", "플랜이 업데이트되었습니다.")
                
                return {
                    "messages": [response],
                    "health_plan_updates": analysis.get("updated_schedule"), 
                    "current_phase": "Consultant" if analysis.get("needs_plan_update") and not analysis.get("updated_schedule") else "WAIT_FOR_FEEDBACK"
                }

            except Exception as e:
                print(f"Tracker Attempt {attempt+1} failed: {e}")
                if attempt == max_retries - 1:
                     # Fallback
                     # If parsing fails, just return content as is (likely plain text)
                     # Ensure 'content' is defined even if invoke fails, or handle it.
                     # For now, assuming content might be empty or from a previous attempt if invoke itself failed.
                     # A safer fallback might be to use a generic message if content is not available.
                     fallback_content = content if 'content' in locals() else "죄송합니다. 현재 요청을 처리할 수 없습니다. 잠시 후 다시 시도해 주세요."
                     
                     analysis = {
                         "feedback_message": fallback_content, 
                         "updated_schedule": [], 
                         "needs_plan_update": False
                     }
                     response = SystemMessage(content=fallback_content)
                     return {
                        "messages": [response],
                        "health_plan_updates": [],
                        "current_phase": "WAIT_FOR_FEEDBACK"
                    }
        
        # This part should ideally not be reached if all retries fail and return.
        # Adding a final fallback return in case of unexpected flow.
        # This will only execute if the loop finishes without a successful return or a final error return.
        # Given the structure, the last 'if attempt == max_retries - 1' should always return.
        # However, for robustness, a final return is good practice.
        return {
            "messages": [SystemMessage(content="죄송합니다. 알 수 없는 오류가 발생했습니다.")],
            "health_plan_updates": [],
            "current_phase": "WAIT_FOR_FEEDBACK"
        }
