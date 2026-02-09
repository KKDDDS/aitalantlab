
from langchain_openai import AzureChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage
from server.workflow.state import HealthState
from server.retrieval.retriever import retrieve_health_info
from server.workflow.http_client import http_client, async_http_client
import os
import json

class ConsultantAgent:
    def __init__(self):
        self.llm = AzureChatOpenAI(
            azure_deployment=os.getenv("AOAI_DEPLOY_GPT4O"),
            openai_api_version="2024-05-01-preview",
            temperature=0.7,
            azure_endpoint=os.getenv("AOAI_ENDPOINT"),
            api_key=os.getenv("AOAI_API_KEY"),
            http_client=http_client,
            # Langchain AzureChatOpenAI might not accept async_client param directly in all versions, 
            # but usually http_client handles the sync interface or underlying openai client config.
            # Let's try passing http_client only first.
        )

    def run(self, state: HealthState) -> HealthState:
        profile = state.get("user_profile", {})
        goal = profile.get("goal", "general health")
        
        # 1. RAG Retrieval
        query = f"Health plan for {goal} with stats: {profile}"
        context = retrieve_health_info(query)
        
        # 3. Prompt Engineering
        # Chain-of-Thought & Structured Output via Prompt
        from datetime import datetime, timedelta
        today = datetime.now().strftime("%Y-%m-%d")
        
        system_prompt = f"""
        당신은 전문 건강 컨설턴트 AI입니다.
        사용자의 데이터와 목표를 바탕으로 개인 맞춤형 주간 건강 계획을 작성하는 것이 목표입니다.
        오늘 날짜: {today}
        
        사용자 프로필:
        {json.dumps(profile, indent=2, ensure_ascii=False)}
        
        관련 건강 가이드라인 (RAG Data):
        {context}
        
        지침:
        1. **사용자의 BMI와 체지방률을 고려하여 영양 및 운동 강도를 결정하세요.**
        2. **스마트 주기화(Smart Periodization)** 전략을 사용하여 4주(28일) 운동 계획을 설계하세요.
           - **운동 라이브러리(Routines)**를 먼저 정의하고, 이를 **28일 청사진(Blueprint)**에 배치하세요.
           - **Week 1 (적응)**: 기본 루틴. 자세와 자극 위주.
           - **Week 2 (성장)**: 과부하 적용 (중량/횟수 증가).
           - **Week 3 (한계 돌파)**: 고강도 훈련.
           - **Week 4 (디로딩)**: 강도를 낮추고 회복/스트레칭 위주. 부상 방지.
           - **휴식 분배**: 근육 회복을 위해 휴식일(Rest)을 전략적으로 배치하세요.
        3. 모든 출력은 **한국어**로 작성하세요.
        
        출력 형식 (JSON Only):
        {{
            "analysis": "분석 내용 (BMI, 체지방률, 주기화 전략 설명 포함)...",
            "nutrition": {{ "calories": "2000kcal", "protein": "150g", "focus": "..." }},
            "routines": {{
                "Lower_Body_A": ["스쿼트 3x12", "런지 3x12", "레그익스텐션 3x15"],
                "Lower_Body_Heavy": ["스쿼트 5x5 (고중량)", "레그프레스 4x8"],
                "Upper_Body_Push": ["벤치프레스 3x10", "오버헤드프레스 3x12"],
                "Active_Recovery": ["전신 스트레칭 20분", "가벼운 산책"],
                "Rest": []
            }},
            "plan_blueprint": [
                {{ "day": 1, "routine_key": "Lower_Body_A", "day_label": "금", "focus": "하체 (적응)" }},
                {{ "day": 2, "routine_key": "Upper_Body_Push", "day_label": "토", "focus": "상체 밀기" }},
                {{ "day": 3, "routine_key": "Rest", "day_label": "일", "focus": "완전 휴식" }},
                // ... 28일치 (Week 1~4의 흐름이 보이도록 작성)
            ],
            "daily_tips": ["팁1", "팁2"]
        }}
        """
        
        messages = [SystemMessage(content=system_prompt)] + state["messages"]
        
        # 3. Generate Response (with Retries)
        max_retries = 3
        health_plan = {}
        
        for attempt in range(max_retries):
            try:
                response = self.llm.invoke(messages)
                content = response.content
                
                # Attempt to parse JSON
                clean_content = content.replace("```json", "").replace("```", "").strip()
                health_plan = json.loads(clean_content)
                
                # Validation
                if "routines" not in health_plan or "plan_blueprint" not in health_plan:
                     raise ValueError("Missing required keys: routines or plan_blueprint")

                # --- RECONSTRUCTION Logic: Blueprint + Library -> Full Schedule ---
                routines = health_plan.get("routines", {})
                blueprint = health_plan.get("plan_blueprint", [])
                
                full_schedule = []
                start_date = datetime.strptime(today, "%Y-%m-%d")
                
                for idx, item in enumerate(blueprint):
                    routine_key = item.get("routine_key")
                    exercises = routines.get(routine_key, [])
                    
                    # Calculate actual date
                    # Assuming blueprint starts at day 1
                    day_offset = idx  # 0-indexed
                    current_date = start_date + timedelta(days=day_offset)
                    date_str = current_date.strftime("%Y-%m-%d")
                    
                    full_schedule.append({
                        "date": date_str,
                        "day_label": item.get("day_label", ""),
                        "focus": item.get("focus", routine_key),
                        "exercises": exercises,
                        "completed": False
                    })
                    
                health_plan["schedule"] = full_schedule
                # ------------------------------------------------------------------

                # Re-format the main chat message to be user-friendly, NOT JSON
                analysis_text = health_plan.get("analysis", "건강 계획이 생성되었습니다!")
                
                # Create a nice summary for the chat
                friendly_message = f"""### 🎉 분석 및 전략
{analysis_text}

---
**✅ 플랜 생성 완료!**
대시보드의 **식단 가이드**와 **운동 스케줄**이 업데이트되었습니다. 
**일일 팁**도 확인해보세요!
"""
                response.content = friendly_message
                
                # If successful, return state immediately
                return {
                    "messages": [response],
                    "rag_context": context,
                    "health_plan": health_plan,
                    "current_phase": "WAIT_FOR_FEEDBACK"
                }
                
            except Exception as e:
                print(f"Attempt {attempt+1} failed: {e}")
                # Optional: Append error to messages to guide LLM? 
                # For simplicity, just retry the same prompt for now.
                if attempt == max_retries - 1:
                     # Fallback on final failure
                    health_plan = {"error": "Could not parse plan", "raw": content if 'content' in locals() else str(e)}
                    # Create a dummy response object if needed or just use the last one
                    if 'response' not in locals():
                         response = SystemMessage(content="오류가 발생했습니다.")
                    
                    response.content = f"⚠️ 플랜을 생성하는 중 오류가 발생했습니다. 잠시 후 다시 시도해주세요.\n\n오류 내용: {e}"
                    
                    return {
                        "messages": [response],
                        "rag_context": context,
                        "health_plan": health_plan,
                        "current_phase": "WAIT_FOR_FEEDBACK"
                    }
        
        # Should be unreachable due to return in loop, but for safety:
        return {"messages": [], "health_plan": {}}
