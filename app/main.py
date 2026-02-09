
import streamlit as st
import requests
import os
import json
from dotenv import load_dotenv

# Load Env
load_dotenv()
API_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

st.set_page_config(page_title="Personal Health AI", page_icon="💪", layout="wide")

# Load CSS
with open("app/style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

if "user_id" not in st.session_state:
    st.session_state.user_id = str(os.urandom(8).hex())

if "plan_generated" not in st.session_state:
    st.session_state.plan_generated = False

if "messages" not in st.session_state:
    st.session_state.messages = []

if "health_plan" not in st.session_state:
    st.session_state.health_plan = {}

# Persistence Helpers
PLAN_FILE = "user_data_plan.json"

def save_data_to_disk(plan, messages):
    data = {
        "health_plan": plan,
        "messages": messages
    }
    try:
        with open(PLAN_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        st.error(f"Failed to save data: {e}")

def load_data_from_disk():
    try:
        if os.path.exists(PLAN_FILE):
            with open(PLAN_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception as e:
        st.error(f"Failed to load data: {e}")
    return None

def main():
    st.title("💪 개인 맞춤형 건강 컨설턴트 AI")
    
    # Sidebar for Profile Input
    with st.sidebar:
        st.header("👤 사용자 프로필")
        
        gender = st.selectbox("성별", ["남성", "여성", "기타"])
        height = st.number_input("키 (cm)", 150, 220, 175)
        weight = st.number_input("몸무게 (kg)", 40, 150, 70)
        body_fat = st.number_input("체지방률 (%)", 5.0, 50.0, 20.0, step=0.5)
        
        # Calculate BMI
        bmi = 0.0
        if height > 0:
            bmi = weight / ((height / 100) ** 2)
        
        st.info(f"📊 **내 BMI 지수:** {bmi:.2f}")
        
        goal = st.selectbox("목표", ["근육 증가", "체중 감량", "현상 유지", "유연성 향상", "심폐지구력 향상"])
        activity = st.select_slider("활동량", ["좌식 생활", "가벼운 활동", "보통", "활동적", "매우 활동적"])
        
        if st.button("플랜 생성하기 ✨", use_container_width=True):
            with st.spinner("AI가 체지방률과 BMI를 분석하여 플랜을 생성 중입니다..."):
                profile = {
                    "gender": gender,
                    "height": height,
                    "weight": weight,
                    "body_fat": body_fat,
                    "bmi": round(bmi, 2),
                    "goal": goal,
                    "activity": activity
                }
                
                try:
                    response = requests.post(
                        f"{API_URL}/plan",
                        json={"user_id": st.session_state.user_id, "profile": profile}
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        st.session_state.plan_generated = True
                        # Store messages and plan
                        st.session_state.health_plan = data.get("current_plan", {})
                        
                        # Add initial message
                        if data.get("messages"):
                            st.session_state.messages = [{"role": "ai", "content": data["messages"][0]}]
                        
                        # Save to Disk (Plan + Messages)
                        save_data_to_disk(st.session_state.health_plan, st.session_state.messages)
                        
                        st.success("플랜 생성 완료!")
                        st.rerun()
                    else:
                        st.error(f"오류: {response.text}")
                except Exception as e:
                    st.error(f"연결 오류: {e}")

        st.divider()
        
        # Persistence Button
        if st.button("💾 저장된 플랜 불러오기", use_container_width=True):
            saved_data = load_data_from_disk()
            if saved_data:
                st.session_state.health_plan = saved_data.get("health_plan", {})
                st.session_state.messages = saved_data.get("messages", [])
                st.session_state.plan_generated = True
                st.success("플랜 및 채팅 불러오기 성공!")
                st.rerun()
            else:
                st.warning("저장된 데이터가 없습니다.")

    # Main Area
    if st.session_state.plan_generated:
        display_dashboard()
    else:
        st.info("👈 왼쪽 사이드바에서 정보를 입력하고 '플랜 생성하기'를 눌러주세요.")

def display_dashboard():
    # 1. Top Section: Nutrition (Static)
    if st.session_state.health_plan:
        plan = st.session_state.health_plan
        nutri = plan.get("nutrition", {})
        
        st.subheader("🥗 식단 가이드")
        nutri_cols = st.columns(4)
        with nutri_cols[0]:
            st.metric("칼로리", nutri.get('calories', 'N/A'))
        with nutri_cols[1]:
            st.metric("단백질", nutri.get('protein', 'N/A'))
        with nutri_cols[2]:
            st.info(f"**중점:** {nutri.get('focus', '균형 잡힌 식단')}")
        with nutri_cols[3]:
            with st.popover("일일 습관"):
                for tip in plan.get("daily_tips", []):
                    st.write(f"- {tip}")

        st.divider()

        # 2. Middle Section: Workout Calendar
        st.subheader("📅 운동 스케줄 (4주)")
        schedule = plan.get("schedule", [])
        
        if schedule:
            # Create 7 columns x N rows efficiently
            chunk_size = 7
            days_chunks = [schedule[i:i + chunk_size] for i in range(0, len(schedule), chunk_size)]
            
            for week_idx, week_days in enumerate(days_chunks):
                cols = st.columns(7)
                for day_idx, col in enumerate(cols):
                    if day_idx < len(week_days):
                        day_plan = week_days[day_idx]
                        date_lbl = day_plan.get("date", f"Day")
                        day_lbl = day_plan.get("day_label", "")
                        focus = day_plan.get("focus", "휴식")
                        
                        short_date = date_lbl[5:] if len(date_lbl) > 5 else date_lbl
                        
                        with col:
                            st.caption(f"{short_date} ({day_lbl})")
                            
                            # Button to open details
                            if st.button(f"{focus}", key=f"btn_w{week_idx}_d{day_idx}", help="상세 내용 보기", use_container_width=True):
                                show_workout_details(day_plan)
                
                st.write("")
                            
        else:
            st.warning("스케줄이 없습니다. 플랜을 다시 생성해주세요.")
            
        st.divider()

    # 3. Bottom Section: Chat & Feedback
    st.subheader("💬 헬스 코치 채팅")
    
    # Chat Container
    chat_container = st.container(height=400)
    with chat_container:
        for msg in st.session_state.messages:
            role = "assistant" if msg["role"] == "ai" else "user"
            avatar = "🤖" if role == "assistant" else "👤"
            with st.chat_message(role, avatar=avatar):
                st.markdown(msg["content"])
            
    # Input
    if prompt := st.chat_input("오늘 하루는 어땠나요? 운동 변경을 원하시나요?"):
        # Add user message immediately
        st.session_state.messages.append({"role": "user", "content": prompt})
        with chat_container:
            with st.chat_message("user", avatar="👤"):
                st.markdown(prompt)
            
        with st.spinner("피드백 분석 및 플랜 조정 중..."):
            try:
                response = requests.post(
                    f"{API_URL}/feedback",
                    json={"user_id": st.session_state.user_id, "feedback": prompt}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    ai_reply = data["messages"][0]
                    st.session_state.messages.append({"role": "ai", "content": ai_reply})
                    
                    with chat_container:
                        with st.chat_message("assistant", avatar="🤖"):
                            st.markdown(ai_reply)
                    
                    # Update plan if changed (full or partial)
                    if data.get("current_plan"):
                        st.session_state.health_plan = data.get("current_plan")
                        save_data_to_disk(st.session_state.health_plan, st.session_state.messages)
                        st.rerun() 
                    elif data.get("updated_schedule"):
                        st.session_state.health_plan["schedule"] = data.get("updated_schedule")
                        save_data_to_disk(st.session_state.health_plan, st.session_state.messages)
                        st.rerun()
                    else:
                        # Even if plan didn't change, we should save the new chat history
                        save_data_to_disk(st.session_state.health_plan, st.session_state.messages)
                else:
                    st.error("응답을 받지 못했습니다.")
            except Exception as e:
                st.error(f"오류: {e}")

@st.dialog("운동 상세 정보")
def show_workout_details(day_plan):
    st.header(f"{day_plan.get('focus')} 루틴")
    st.subheader(f"날짜: {day_plan.get('date')}")
    
    exercises = day_plan.get("exercises", [])
    if exercises:
        for ex in exercises:
            st.checkbox(ex, key=f"chk_{ex}_{day_plan.get('date')}")
    else:
        st.info("휴식일이거나 특별한 운동이 없습니다.")
        
    st.caption("운동을 완료하면 체크하세요!")

if __name__ == "__main__":
    main()
