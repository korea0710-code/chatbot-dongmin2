import streamlit as st
from openai import OpenAI

st.set_page_config(page_title="야식 챗봇 🍜", page_icon="🍢")

# 페이지 타이틀과 간단 설명
st.title("🍜 야식 추천 챗봇")
st.write(
    "야식 추천과 관련된 대화를 자연스럽게 이어가는 챗봇입니다. ``.streamlit/secrets.toml``에 `OPENAI_API_KEY`가 설정되어 있어야 자동으로 작동합니다."
)

# 비밀키를 .streamlit/secrets.toml에서 불러옵니다.
openai_api_key = st.secrets.get("OPENAI_API_KEY")
if not openai_api_key:
    st.error(
        "앱 설정 오류: `.streamlit/secrets.toml`에 `OPENAI_API_KEY`를 설정해주세요.",
        icon="🗝️",
    )
else:
    # OpenAI 공식 SDK 클라이언트 생성
    client = OpenAI(api_key=openai_api_key)

    # 세션 상태: 메시지 저장
    if "messages" not in st.session_state:
        # system 메시지로 챗봇의 역할을 고정: 야식 메뉴 추천 + 대화 이어가기
        st.session_state.messages = [
            {
                "role": "system",
                "content": (
                    "당신은 친절하고 실용적인 '야식 추천 전문가' 챗봇입니다. "
                    "사용자가 현재 상황(예: 배가 고픈 정도, 식사 선호, 알레르기, 조리 가능 여부, 배달 선호 등)을 알려주면 "
                    "그에 맞춰 3가지 추천 메뉴를 제안하고, 간단한 추천 이유(한 문장)와 빠른 조리 팁 또는 배달 주문 팁을 함께 제공하세요. "
                    "추천 후에는 사용자의 취향을 더 묻는 질문을 던져 대화를 자연스럽게 이어가세요. "
                    "답변은 한국어로 하며, 가벼운 친근한 어투를 유지하세요."
                ),
            }
        ]

    # 사이드바: 대화 초기화 버튼
    with st.sidebar:
        st.header("옵션")
        if st.button("대화 초기화"):
            st.session_state.messages = [m for m in st.session_state.messages if m["role"] == "system"]
            st.experimental_rerun()

    # 기존 대화 표시
    for msg in st.session_state.messages:
        if msg["role"] in ("user", "assistant"):
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    # 사용자 입력 (입력창은 항상 보이며, API 키 입력창은 제거)
    prompt = st.chat_input("무엇을 도와드릴까요? (예: '오늘 늦게 먹기 좋은 매콤한 야식 추천해줘')")
    if prompt:
        # 사용자 메시지 저장 및 화면에 표시
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # API 호출 준비: 최근 대화 컨텍스트 전달
        messages_for_api = [
            {"role": m["role"], "content": m["content"]}
            for m in st.session_state.messages
        ]

        try:
            # gpt-4o-mini 모델을 사용하여 응답 생성 (비동기 스트리밍 대신 단일 응답 처리)
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages_for_api,
                temperature=0.7,
                max_tokens=500,
            )

            # 응답 텍스트 추출
            assistant_text = ""
            if resp and getattr(resp, "choices", None):
                # 안전하게 접근
                choice0 = resp.choices[0]
                # 일부 클라이언트 버전은 message 속성에 content를 가집니다.
                if getattr(choice0, "message", None) and getattr(choice0.message, "content", None):
                    assistant_text = choice0.message.content
                else:
                    # 혹시 구조가 다를 경우 문자열로 변환
                    assistant_text = str(choice0)
            else:
                assistant_text = "죄송합니다. 응답을 받아오지 못했습니다."

            # 화면에 표시 및 세션 저장
            with st.chat_message("assistant"):
                st.markdown(assistant_text)
            st.session_state.messages.append({"role": "assistant", "content": assistant_text})

        except Exception as e:
            st.error(f"오류 발생: {e}")
