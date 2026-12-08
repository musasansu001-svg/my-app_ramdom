
import streamlit as st
import pandas as pd
import random
import uuid


import re

def normalize_answer(value):

    value = str(value).strip()

    # カンマ、空白を除去
    value = value.replace(",", "")
    value = value.replace("，", "")
    value = value.replace(" ", "")
    value = value.replace("　", "")

    # 3分30秒 → 210秒
    match = re.fullmatch(
        r"(\d+)分(?:(\d+(?:\.\d+)?)秒?)?",
        value
    )

    if match:
        minutes = float(match.group(1))
        seconds = float(match.group(2) or 0)
        return minutes * 60 + seconds

    # 3:30 → 210秒
    match = re.fullmatch(
        r"(\d+):(\d+(?:\.\d+)?)",
        value
    )

    if match:
        return float(match.group(1)) * 60 + float(match.group(2))

    # 3.5分 → 210秒
    match = re.fullmatch(
        r"(\d+(?:\.\d+)?)分",
        value
    )

    if match:
        return float(match.group(1)) * 60

    # 数字のみ
    try:
        return float(value)
    except ValueError:
        return value

# =====================================
# ページ設定
# =====================================
st.set_page_config(
    page_title="中学受験　塾 by むさ",
    page_icon="✏️",
    layout="centered"
)

# =====================================
# CSV読み込み
# =====================================
@st.cache_data
def load_questions():

    try:
        df = pd.read_csv(
            "question.csv",
            dtype={"answer": str},
            encoding="utf-8-sig"
        )

    except UnicodeDecodeError:
        df = pd.read_csv(
            "question.csv",
            dtype={"answer": str},
            encoding="cp932"
        )

    # 必須列の確認
    required_columns = [
        "id",
        "category",
        "sub_category",
        "difficulty",
        "school",
        "year",
        "question",
        "answer",
        "explanation"
    ]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:
        st.error(f"CSVに必要な列がありません：{missing}")
        st.stop()

    # 解答が空欄の問題を除外
    df = df.dropna(subset=["question", "answer"])

    return df.reset_index(drop=True)


df = load_questions()

# =====================================
# タイトル
# =====================================
st.title("✏️ 中学受験　塾 by むさ")

st.write(
    "問題をランダムに選んで、何問でもチャレンジできます！"
)

st.divider()

# =====================================
# 出題数選択
# =====================================
total_questions = len(df)

if total_questions == 0:
    st.error("出題できる問題がありません。")
    st.stop()

st.subheader("出題設定")

options = [n for n in [5, 10, 20] if n <= total_questions]

options.append(total_questions)

# 重複を除く
options = list(dict.fromkeys(options))

num_questions = st.selectbox(
    "出題する問題数",
    options,
    format_func=lambda x:
        "全問" if x == total_questions else f"{x}問"
)

if st.button("🎲 ランダムに出題する", type="primary"):

    # 重複なしでランダム抽出
    selected = df.sample(
        n=num_questions
    ).to_dict("records")

    st.session_state.quiz_questions = selected

    # 新しい出題セットのID
    st.session_state.quiz_id = str(uuid.uuid4())

    # 採点結果を初期化
    st.session_state.quiz_results = None

    st.rerun()


# =====================================
# 問題表示
# =====================================
if "quiz_questions" in st.session_state:

    questions = st.session_state.quiz_questions
    quiz_id = st.session_state.quiz_id

    st.divider()

    st.subheader(
        f"今回の問題：全{len(questions)}問"
    )

    # 回答フォーム
    with st.form("answer_form"):

        answers = []

        for i, q in enumerate(questions):

            st.markdown(f"### 第{i + 1}問")

            st.caption(
                f"分野：{q['category']} / "
                f"{q['sub_category']} / "
                f"難易度：{q['difficulty']}"
            )

            st.write(q["question"])

            answer = st.text_input(
                "解答を入力してください",
                key=f"answer_{quiz_id}_{i}"
            )

            answers.append(answer)

            st.divider()

        submitted = st.form_submit_button(
            "📝 まとめて採点する",
            type="primary"
        )

    # =================================
    # 採点処理
    # =================================
    if submitted:

        results = []

        for i, q in enumerate(questions):

            user_answer = answers[i]

            # カンマ・空白を除去
            user_answer = (
                str(user_answer)
                .replace(",", "")
                .replace("，", "")
                .replace(" ", "")
                .replace("　", "")
                .strip()
            )

            correct_answer = (
                str(q["answer"])
                .replace(",", "")
                .replace("，", "")
                .replace(" ", "")
                .replace("　", "")
                .strip()
            )

            is_correct = (
               normalize_answer(user_answer)
               == normalize_answer(correct_answer)
               and user_answer != ""
            )

            results.append({
                "user_answer": user_answer,
                "correct_answer": correct_answer,
                "is_correct": is_correct
            })

        st.session_state.quiz_results = results

    # =================================
    # 結果表示
    # =================================
    results = st.session_state.quiz_results

    if results is not None:

        correct_count = sum(
            1 for r in results if r["is_correct"]
        )

        total = len(results)

        score = correct_count / total * 100

        st.divider()

        st.header("🏆 採点結果")

        st.metric(
            "正解数",
            f"{correct_count} / {total} 問"
        )

        st.metric(
            "正答率",
            f"{score:.1f}%"
        )

        if correct_count == total:
            st.success("全問正解！素晴らしいです！")
        elif score >= 70:
            st.success("よくできました！")
        else:
            st.info("解説を確認して復習しましょう！")

        st.divider()

        st.subheader("問題ごとの結果")

        for i, q in enumerate(questions):

            r = results[i]

            with st.expander(
                f"第{i + 1}問："
                + ("⭕ 正解" if r["is_correct"] else "❌ 不正解"),
                expanded=not r["is_correct"]
            ):

                st.write(q["question"])

                st.write(
                    f"あなたの解答：{r['user_answer'] or '未回答'}"
                )

                st.write(
                    f"正解：{r['correct_answer']}"
                )

                st.markdown("**解説**")

                st.write(q["explanation"])

        st.divider()

        if st.button("🔄 もう一度ランダムに挑戦する"):

            st.session_state.quiz_questions = []
            st.session_state.quiz_results = None

            st.rerun()

# =====================================
# 問題数表示
# =====================================
st.sidebar.title("問題データ")

st.sidebar.metric(
    "登録問題数",
    f"{total_questions}問"
)

st.sidebar.write(
    "CSVに問題を追加すると、出題対象も増えます。"
)

# =====================================
# YouTube・noteへのリンク
# =====================================

st.divider()

st.subheader("📚 むさの算数学習コンテンツ")

st.markdown(
    """
    ### 🎥 YouTube  学校別の予想問題の解説動画を投稿してます
    [中学受験 塾 by むさ](https://www.youtube.com/channel/UCLRSIwS6mGemdKWtP71rI5Q) 

    ### 📖 note　学校別の予想問題、解答用紙、解答、解説を記載してます
    [むさの中学受験算数教材](https://note.com/musasansu_001)
    """
)
