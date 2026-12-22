"""시간을 움직이는 시계 — 초등 수학 학습용 Streamlit 앱."""

from dataclasses import dataclass
import math
import random

from PIL import Image, ImageDraw, ImageFont

N_QUESTIONS = 5
STAGES = {
    1: ("시계를 움직여요", "시곗바늘을 움직여 걸린 시간을 확인해요."),
    2: ("혼자 계산해요", "시계 없이 출발과 도착 시각을 보고 풀어요."),
    3: ("도착 시각을 찾아요", "출발 시각과 걸린 시간으로 끝 시각을 구해요."),
}


@dataclass(frozen=True)
class Question:
    activity: str
    start: int
    elapsed: int

    @property
    def end(self):
        return self.start + self.elapsed


# 하루 안에서 오전/오후 전환도 경험할 수 있는 초등 수준 문제.
QUESTION_BANK = [
    Question("학교 가기", 8 * 60 + 45, 35),
    Question("책 읽기", 9 * 60 + 10, 25),
    Question("그림 그리기", 10 * 60 + 50, 30),
    Question("운동하기", 14 * 60 + 25, 40),
    Question("점심 준비하기", 11 * 60 + 40, 35),
    Question("종이접기", 13 * 60 + 15, 20),
    Question("친구와 놀기", 15 * 60 + 50, 45),
    Question("박물관 둘러보기", 10 * 60 + 20, 40),
    Question("공원 산책하기", 16 * 60 + 5, 30),
    Question("미술 작품 만들기", 9 * 60 + 35, 80),
    Question("기차 여행하기", 11 * 60 + 25, 75),
    Question("도서관에서 공부하기", 13 * 60 + 45, 90),
    Question("악기 연습하기", 15 * 60 + 30, 60),
    Question("수영 연습하기", 10 * 60 + 55, 65),
]


def new_questions(stage, rng=None):
    rng = rng or random
    if stage == 1:
        pool = [q for q in QUESTION_BANK[1:] if q.elapsed <= 60]
        return [QUESTION_BANK[0], *rng.sample(pool, N_QUESTIONS - 1)]
    return rng.sample(QUESTION_BANK, N_QUESTIONS)


def format_time(minutes):
    hour, minute = divmod(minutes % 1440, 60)
    return f"{'오전' if hour < 12 else '오후'} {hour % 12 or 12}시 {minute:02d}분"


def time_parts(minutes):
    hour, minute = divmod(minutes % 1440, 60)
    return ("오전" if hour < 12 else "오후", hour % 12 or 12, minute)


def to_minutes(period, hour, minute):
    if period not in ("오전", "오후") or not 1 <= hour <= 12 or not 0 <= minute <= 59:
        raise ValueError("시각 입력 범위를 확인하세요.")
    return (hour % 12 + (12 if period == "오후" else 0)) * 60 + minute


def clock_angles(total_minutes):
    """12시를 0도로 하는 바늘의 시계방향 각도 (시침, 분침)."""
    return (total_minutes % 720 * 0.5, total_minutes % 60 * 6)


def clock_image(total_minutes):
    """Pillow로 직접 그린 아날로그 시계. 분침 변화에 시침도 연동된다."""
    size = 600
    img = Image.new("RGB", (size, size), "#EFF5FC")
    d = ImageDraw.Draw(img)
    c = size / 2
    d.ellipse((24, 24, 576, 576), fill="#FFFFFF", outline="#D9E6F4", width=7)
    d.ellipse((38, 38, 562, 562), outline="#183A61", width=6)

    def xy(deg, radius):
        a = math.radians(deg)
        return (c + math.sin(a) * radius, c - math.cos(a) * radius)

    for tick in range(60):
        major = tick % 5 == 0
        d.line([xy(tick * 6, 234 if major else 247), xy(tick * 6, 258)],
               fill="#36536F" if major else "#B7C6D6", width=5 if major else 2)
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 38)
    except OSError:
        font = ImageFont.load_default(size=38)

    for number in range(1, 13):
        d.text(xy(number * 30, 195), str(number), font=font,
               fill="#183A61", anchor="mm")

    hour, minute = clock_angles(total_minutes)
    d.line([(c, c), xy(hour, 126)], fill="#193B64", width=21)
    d.ellipse((c-10, c-10, c+10, c+10), fill="#193B64")
    d.line([(c, c), xy(minute, 205)], fill="#187FDF", width=12)
    d.ellipse((c-12, c-12, c+12, c+12), fill="#193B64")
    return img


def next_hour(q):
    return (q.start // 60 + 1) * 60


def hint(q, stage, count):
    boundary = next_hour(q)
    crosses = q.end >= boundary
    if stage == 3:
        if count == 1:
            return "출발 시각에서 걸린 시간만큼 앞으로 움직여 보세요. 60분이 되면 한 시간이 지나가요."
        if crosses:
            a = boundary - q.start
            b = q.elapsed - a
            return f"먼저 {format_time(boundary)}까지 {a}분을 움직여요. 그다음 남은 {b}분을 더해 보세요."
        return "출발 시각의 '분'에 걸린 시간을 더해 보세요. 시간과 분을 각각 확인해요."
    if count == 1:
        if crosses:
            return "먼저 출발 시각에서 다음 정각까지 몇 분이 걸리는지 생각해 볼까요?"
        return "시계에서 출발할 때의 분과 도착할 때의 분을 비교해 보세요."
    if crosses:
        a = boundary - q.start
        return f"{format_time(boundary)}까지는 {a}분이에요. 그 정각부터 도착할 때까지 걸린 시간을 더해 보세요."
    return f"도착 시각의 분에서 출발 시각의 분({q.start % 60}분)을 빼 보세요."


def solution(q, stage):
    boundary = next_hour(q)
    if q.end >= boundary:
        a = boundary - q.start
        b = q.end - boundary
        if stage == 3:
            return (f"{format_time(q.start)} → {format_time(boundary)} ({a}분), "
                    f"남은 {b}분을 더하면 {format_time(q.end)}이에요.")
        return (f"{format_time(boundary)}까지 {a}분, "
                f"그다음 {b}분.  {a} + {b} = {q.elapsed}분이에요.")
    if stage == 3:
        return f"{q.start % 60}분에 {q.elapsed}분을 더하면 {format_time(q.end)}이에요."
    return f"{q.end % 60} - {q.start % 60} = {q.elapsed}분이에요."


def main():
    import streamlit as st

    st.set_page_config(page_title="시간을 움직이는 시계", page_icon="🕒", layout="centered")
    st.markdown("""
<style>
.block-container {max-width: 850px; padding-top: 2.1rem; padding-bottom: 3rem;}
h1 {font-size: clamp(1.8rem, 5vw, 2.65rem) !important; letter-spacing: -0.055em;}
h2 {font-size: 1.5rem !important; letter-spacing: -0.035em;}
[data-testid="stButton"] button {min-height: 3rem; border-radius: 13px; font-weight: 650;}
[data-testid="stSlider"] {padding-top:.25rem;}
[data-testid="stMetricValue"] {font-size: 1.8rem;}
div[data-testid="stVerticalBlockBorderWrapper"] {border-radius: 18px;}
@media (max-width: 600px) {.block-container {padding-top:1.15rem;}}
</style>
""", unsafe_allow_html=True)

    if "game" not in st.session_state:
        st.session_state.game = None
    if "round_no" not in st.session_state:
        st.session_state.round_no = 0

    def start(stage):
        st.session_state.round_no += 1
        st.session_state.game = {
            "stage": stage, "questions": new_questions(stage),
            "index": 0, "wrong": 0, "done": False, "revealed": False,
            "history": [], "round": st.session_state.round_no,
        }
        st.rerun()

    def home():
        st.session_state.game = None
        st.rerun()

    st.title("🕒 시간을 움직이는 시계")
    game = st.session_state.game
    if game is None:
        st.write("시곗바늘을 움직여 시간의 흐름을 알아보고, 혼자서도 시간을 계산해 보아요.")
        with st.container(border=True):
            a, b = st.columns([1, 1])
            with a:
                st.image(clock_image(525), width=200)
                st.caption("오전 8시 45분")
            with b:
                st.image(clock_image(560), width=200)
                st.caption("오전 9시 20분")
            st.markdown("**두 시각 사이에는 얼마나 많은 시간이 흘렀을까요?**")

        st.subheader("어떤 활동을 할까요?")
        for stage, (title, desc) in STAGES.items():
            with st.container(border=True):
                st.markdown(f"**{stage}단계 · {title}**")
                st.write(desc)
                if st.button(f"{stage}단계 시작", key=f"start_{stage}", type="primary" if stage == 1 else "secondary"):
                    start(stage)
        st.caption("각 단계는 5문제예요. 이름이나 개인정보를 입력하지 않아도 돼요.")
        return

    stage = game["stage"]
    st.caption(f"{stage}단계 · {STAGES[stage][0]}")
    if st.button("← 단계 선택으로", key="home"):
        home()

    if game["index"] >= len(game["questions"]):
        history = game["history"]
        first = sum(x["wrong"] == 0 and not x["revealed"] for x in history)
        solved = sum(not x["revealed"] for x in history)
        st.header("학습을 마쳤어요! 🎉")
        st.progress(1.0)
        c1, c2, c3 = st.columns(3)
        c1.metric("완료한 문제", f"{len(history)}/5")
        c2.metric("첫 도전에 성공", f"{first}/5")
        c3.metric("스스로 해결", f"{solved}/5")
        st.write("처음부터 맞히지 못해도 괜찮아요. 다시 생각해서 해결하는 것도 중요한 학습이에요.")
        review = [r for r in history if r["wrong"] > 0 or r["revealed"]]
        if review:
            st.subheader("다시 살펴볼 문제")
            for r in review:
                q = r["question"]
                with st.container(border=True):
                    st.markdown(f"**{r['index'] + 1}번 · {q.activity}**")
                    st.write(f"{format_time(q.start)} → {format_time(q.end)}")
                    st.write(solution(q, stage))
                    st.caption("풀이를 확인한 문제" if r["revealed"] else f"{r['wrong']}번 다시 생각하고 해결했어요.")
        else:
            st.success("모든 문제를 첫 도전에 해결했어요!")
        if stage < 3:
            if st.button(f"{stage + 1}단계 도전하기", type="primary", key="next_stage"):
                start(stage + 1)
        if st.button("같은 단계 다시 하기", key="restart"):
            start(stage)
        return

    idx = game["index"]
    q = game["questions"][idx]
    key = f"r{game['round']}_q{idx}"
    st.progress(idx / N_QUESTIONS, text=f"{idx + 1} / {N_QUESTIONS} 문제")
    with st.container(border=True):
        st.subheader(f"{q.activity}")
        col1, col2 = st.columns(2)
        with col1:
            st.caption("시작 시각")
            st.markdown(f"### {format_time(q.start)}")
        with col2:
            st.caption("끝 시각" if stage != 3 else "걸린 시간")
            st.markdown(f"### {format_time(q.end) if stage != 3 else str(q.elapsed) + '분'}")
        st.markdown("**총 몇 분이 걸렸을까요?**" if stage != 3 else "**몇 시 몇 분에 끝났을까요?**")

    show_clock = stage == 1 or (game["wrong"] >= 3 and not game["done"])
    if show_clock:
        with st.container(border=True):
            st.markdown("**시곗바늘을 움직여 보아요**")
            st.caption("아래 조절 막대를 밀어서 시계의 움직임을 관찰해요.")
            # 범위는 문제의 정답에 의존하지 않는다.
            moved = st.slider("시간 이동 (분)", 0, 120, 0, 1, key=key + "_slider")
            a, b = st.columns(2)
            with a:
                st.image(clock_image(q.start + moved), width=260)
                st.markdown(f"**{format_time(q.start + moved)}**")
                st.caption("움직이는 시계")
            with b:
                if stage == 3:
                    st.image(clock_image(q.start), width=260)
                    st.markdown(f"**{format_time(q.start)}**")
                    st.caption("출발 시계")
                else:
                    st.image(clock_image(q.end), width=260)
                    st.markdown(f"**{format_time(q.end)}**")
                    st.caption("도착 시계")
            st.metric("지나간 시간", f"{moved}분")
            if stage != 3 and q.start + moved == q.end:
                st.success("두 시계의 시각이 같아졌어요!")
            elif stage == 3 and moved == q.elapsed:
                st.success("필요한 시간만큼 움직였어요!")

    if game["done"]:
        if game["revealed"]:
            st.info("풀이를 함께 살펴봐요.")
        else:
            st.success("정답이에요! 시간을 정확하게 계산했어요.")
        if stage != 3:
            st.markdown(f"**답: {q.elapsed}분**")
        else:
            st.markdown(f"**답: {format_time(q.end)}**")
        st.write(solution(q, stage))
        if st.button("결과 보기" if idx == N_QUESTIONS - 1 else "다음 문제 →", type="primary", key=key+"_next"):
            game["history"].append({"index": idx, "question": q, "wrong": game["wrong"], "revealed": game["revealed"]})
            game.update(index=idx + 1, wrong=0, done=False, revealed=False)
            st.rerun()
        return

    if game["wrong"]:
        st.warning("괜찮아요! 힌트를 보고 다시 생각해 볼까요?")
        st.info(f"힌트 {min(game['wrong'], 3)} · {hint(q, stage, game['wrong'])}")
        if game["wrong"] >= 3:
            st.caption("시계를 직접 움직여서 확인할 수 있어요.")

    if stage != 3:
        value = st.number_input("걸린 시간 (분)", min_value=0, max_value=120,
                                value=None, step=1, placeholder="분을 입력해요", key=key+"_answer")
        ready = value is not None
        correct = ready and value == q.elapsed
    else:
        a, b, c = st.columns(3)
        with a:
            period = st.selectbox("오전 / 오후", ["오전", "오후"], index=None, placeholder="선택", key=key+"_period")
        with b:
            hour = st.number_input("시", min_value=1, max_value=12, value=None, step=1, placeholder="1~12", key=key+"_hour")
        with c:
            minute = st.number_input("분", min_value=0, max_value=59, value=None, step=1, placeholder="0~59", key=key+"_minute")
        ready = period is not None and hour is not None and minute is not None
        correct = ready and to_minutes(period, hour, minute) == q.end
    if st.button("다시 확인하기" if game["wrong"] else "정답 확인하기", type="primary", key=key+"_submit"):
        if not ready:
            st.error("답을 모두 입력해 주세요.")
        else:
            if correct:
                game["done"] = True
            else:
                game["wrong"] += 1
            st.rerun()
    if game["wrong"] >= 3:
        if st.button("풀이 확인하기", key=key+"_reveal"):
            game["done"] = True
            game["revealed"] = True
            st.rerun()


if __name__ == "__main__":
    main()
