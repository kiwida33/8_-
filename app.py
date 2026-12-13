import time
import pandas as pd
import streamlit as st


# 판독 규칙 데이터베이스
TOXIC_CLAUSE_RULES = {
    "전월세 임대차 계약서": [
        {
            "keywords": ["전입신고 금지", "확정일자 불가", "전입신고 불가", "주소이전 금지"],
            "level": "매우 위험",
            "summary": "보증금을 지키는 핵심 권리인 전입신고와 확정일자를 막는 조항으로 강행규정 위반에 해당하여 법적 효력이 없습니다.",
            "law": "주택임대차보호법 제3조(대항력) 및 제10조(강행규정 위반 임차인 불리 약정 무효)",
            "fix": "임차인은 잔금 지급과 동시에 전입신고 및 확정일자를 부여받으며, 임대인은 이에 적극 협조한다."
        },
        {
            "keywords": ["보증보험 불가", "전세보증금반환보증 불가", "보증보험 가입 협조 불가"],
            "level": "매우 위험",
            "summary": "임차인의 보증금 반환보증 가입을 제한하는 불공정 특약으로, 보증금 미반환 사고 시 큰 피해로 이어질 수 있습니다.",
            "law": "민간임대주택에 관한 특별법 제49조 및 주택임대차보호법 제10조",
            "fix": "임대인은 임차인의 전세보증금 반환보증 가입에 필요한 서류 발급 및 절차에 적극 협조하며, 목적물 하자로 가입 불가 시 계약을 무효로 하고 계약금을 즉시 반환한다."
        },
        {
            "keywords": ["다음 세입자", "보증금 반환 지연", "후속 임차인", "새로운 세입자"],
            "level": "위험",
            "summary": "만기일에 보증금을 돌려주는 것은 임대인의 법적 의무이며, 후속 세입자 입주 여부를 조건으로 반환을 미룰 수 없습니다.",
            "law": "주택임대차보호법 제3조 및 민법 제536조(보증금 반환과 목적물 인도의 동시이행 의무)",
            "fix": "임대인은 임대차 기간 만료일에 후속 임차인 입주 여부와 관계없이 임차인에게 보증금 전액을 즉시 반환한다."
        },
        {
            "keywords": ["모든 수리", "보일러", "누수", "원상복구 전액", "수리비 전액"],
            "negative_context": ["임차인", "세입자", "부담", "책임", "배상"],
            "level": "위험",
            "summary": "건물 노후화로 인한 보일러, 누수 등 주요 설비 수리 의무를 임차인에게 부당하게 떠넘기는 조항입니다.",
            "law": "민법 제623조(임대인의 목적물 사용·수익 상태 유지 및 수선의무)",
            "fix": "임차인의 고의·과실 파손 및 단순 소모품 교체를 제외한 주요 시설물(보일러, 누수 등)의 노후 수리는 임대인이 부담한다."
        }
    ],
    "근로계약서": [
        {
            "keywords": ["수습", "80%", "70%", "최저임금 감액", "최저임금 미만"],
            "level": "위험",
            "summary": "1년 미만 계약에서는 수습기간 최저임금 감액이 불가하며, 1년 이상 계약이라도 수습 3개월 이내 최대 10%(90% 지급)까지만 감액 가능합니다.",
            "law": "최저임금법 제5조 제2항(1년 이상 계약 시 3개월 이내 최대 10% 감액 제한)",
            "fix": "근로계약 기간이 1년 미만인 경우 수습기간 감액을 적용하지 않으며, 근무 첫날부터 법정 최저임금 100% 이상을 지급한다."
        },
        {
            "keywords": ["무단퇴사", "손해배상", "급여 공제", "위약금", "배상금"],
            "level": "위험",
            "summary": "퇴사 시 일정 금액을 배상한다는 위약금 예정 약정과 임금에서 일방적으로 돈을 제하고 지급하는 급여 공제는 불법입니다.",
            "law": "근로기준법 제20조(위약 예정의 금지) 및 제43조(임금 전액불 지급 원칙)",
            "fix": "근로자가 퇴직하고자 할 때에는 인수인계를 위해 14일 전에 통보하도록 노력하며, 기왕의 근로에 대한 임금은 어떠한 경우에도 전액 지급한다."
        },
        {
            "keywords": ["주휴수당 미지급", "주휴수당 포함 간주", "주휴수당 없음", "주휴수당 제외"],
            "level": "위험",
            "summary": "주 15시간 이상 개근 시 발생하는 주휴수당을 지급하지 않기로 합의했더라도 근로기준법 기준 미달로 무효입니다.",
            "law": "근로기준법 제55조(유급주휴일) 및 제15조(법 기준 미달 근로조건 무효)",
            "fix": "1주 소정근로시간이 15시간 이상이고 개근한 경우, 근로기준법에 따라 유급주휴일 및 주휴수당을 별도로 산정하여 지급한다."
        },
        {
            "keywords": ["포괄임금", "연장근로수당 포함", "야간수당 미지급", "추가수당 없음"],
            "level": "위험",
            "summary": "실제 연장·야간·휴일 근로시간에 따른 법정 가산수당을 지급하지 않고 시급에 모두 포함된 것으로 간주하는 포괄임금 오남용 조항입니다.",
            "law": "근로기준법 제56조(연장·야간 및 휴일 근로 가산수당 지급 의무)",
            "fix": "소정근로시간을 초과하는 연장·야간·휴일 근로가 발생할 경우 근로기준법 제56조에 따라 통상임금의 50% 이상을 가산하여 별도 지급한다."
        }
    ]
}


def apply_custom_ui_style():
    """
    딥 인디고 & 슬레이트 블루 기반의 컬러 테마와 카드형 사이드바 메뉴를 적용하는 CSS 스타일 함수
    """
    st.markdown(
        """
        <style>
            .stApp {
                background-color: #f4f7fb;
            }
            .block-container {
                max-width: 1020px;
                padding-top: 2.2rem;
                padding-bottom: 4rem;
                background-color: #ffffff;
                border-radius: 16px;
                box-shadow: 0 4px 24px rgba(15, 23, 42, 0.05);
                margin-top: 1.2rem;
                margin-bottom: 2rem;
                padding-left: 2.8rem;
                padding-right: 2.8rem;
            }

            .main-hero-title {
                font-size: 1.95rem;
                font-weight: 700;
                color: #1e3a8a;
                letter-spacing: -0.02em;
                margin-bottom: 6px;
            }
            .main-hero-sub {
                font-size: 0.98rem;
                color: #475569;
                margin-bottom: 0;
            }

            /* 중요 키워드 컬러 배지 */
            .kw-accent {
                font-size: 0.95rem;
                font-weight: 500;
                color: #1e3a8a;
                background-color: #eff6ff;
                padding: 2px 7px;
                border-radius: 5px;
                border-bottom: 1.5px solid #93c5fd;
            }
            .kw-danger {
                font-size: 0.95rem;
                font-weight: 500;
                color: #b91c1c;
                background-color: #fef2f2;
                padding: 2px 7px;
                border-radius: 5px;
                border-bottom: 1.5px solid #fca5a5;
            }
            .kw-warn {
                font-size: 0.95rem;
                font-weight: 500;
                color: #b45309;
                background-color: #fffbeb;
                padding: 2px 7px;
                border-radius: 5px;
                border-bottom: 1.5px solid #fcd34d;
            }

            /* 사이드바 배경 및 카드형 메뉴 */
            [data-testid="stSidebar"] {
                background-color: #0f172a;
                border-right: 1px solid #1e293b;
            }
            [data-testid="stSidebar"] h1,
            [data-testid="stSidebar"] h2,
            [data-testid="stSidebar"] h3,
            [data-testid="stSidebar"] p,
            [data-testid="stSidebar"] span {
                color: #e2e8f0;
            }
            [data-testid="stSidebar"] div[role="radiogroup"] > label {
                background-color: #1e293b;
                border: 1.5px solid #334155;
                border-radius: 12px;
                padding: 13px 15px;
                margin-bottom: 10px;
                transition: all 0.2s ease;
                cursor: pointer;
                width: 100%;
            }
            [data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
                border-color: #60a5fa;
                background-color: #26354d;
                transform: translateX(4px);
            }
            [data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
                background: linear-gradient(135deg, #1d4ed8 0%, #1e40af 100%);
                border-color: #93c5fd;
                box-shadow: 0 6px 16px rgba(29, 78, 216, 0.35);
            }
            [data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) p {
                color: #ffffff !important;
                font-weight: 600 !important;
            }
            [data-testid="stSidebar"] div[role="radiogroup"] > label p {
                font-size: 0.92rem !important;
                color: #cbd5e1 !important;
                line-height: 1.42;
            }

            /* 사용자 가이드 배너 박스 */
            .guide-banner {
                background: linear-gradient(to right, #eff6ff, #f8fafc);
                border-left: 4px solid #1d4ed8;
                border-top: 1px solid #dbeafe;
                border-right: 1px solid #dbeafe;
                border-bottom: 1px solid #dbeafe;
                border-radius: 8px;
                padding: 16px 20px;
                margin-bottom: 1.5rem;
            }
            .guide-title {
                font-weight: 600;
                font-size: 1.0rem;
                color: #1e3a8a;
                margin-bottom: 6px;
            }
            .guide-desc {
                font-size: 0.92rem;
                color: #334155;
                line-height: 1.65;
                margin: 0;
            }

            /* 단계 표시 배지 및 제목 */
            .step-header {
                display: inline-block;
                background-color: #1d4ed8;
                color: #ffffff;
                font-size: 0.8rem;
                font-weight: 600;
                padding: 3px 10px;
                border-radius: 6px;
                margin-bottom: 6px;
                letter-spacing: 0.03em;
            }
            .step-title {
                font-size: 1.08rem;
                font-weight: 600;
                color: #0f172a;
                margin-bottom: 8px;
            }

            /* 사례 비교 카드 스타일 */
            .case-card {
                background-color: #f8fafc;
                border: 1px solid #cbd5e1;
                border-radius: 10px;
                padding: 18px 20px;
                margin-bottom: 14px;
            }
            .case-card-header {
                font-size: 1.05rem;
                font-weight: 600;
                color: #0f172a;
                margin-bottom: 10px;
            }
            .case-bad-box {
                background-color: #fef2f2;
                border-left: 4px solid #dc2626;
                padding: 10px 14px;
                border-radius: 4px;
                margin-bottom: 8px;
                font-size: 0.93rem;
                color: #7f1d1d;
            }
            .case-good-box {
                background-color: #f0fdf4;
                border-left: 4px solid #16a34a;
                padding: 10px 14px;
                border-radius: 4px;
                font-size: 0.93rem;
                color: #14532d;
            }

            .stButton > button[kind="primary"] {
                background-color: #1d4ed8;
                border-color: #1d4ed8;
                font-size: 1.0rem;
                font-weight: 600;
                padding: 0.6rem 1rem;
                border-radius: 8px;
            }
            .stButton > button[kind="primary"]:hover {
                background-color: #1e40af;
                border-color: #1e40af;
            }
            .stDataFrame {
                border: 1px solid #cbd5e1;
                border-radius: 8px;
            }
        </style>
        """,
        unsafe_allow_html=True
    )


def render_guide_box(title: str, description_html: str):
    """
    화면 상단에 사용자 행동 지침과 컬러 키워드를 렌더링하는 가이드 박스 함수
    """
    st.markdown(
        f"""
        <div class="guide-banner">
            <div class="guide-title">{title}</div>
            <p class="guide-desc">{description_html}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_step_label(step_num: str, title: str):
    """
    단계 배지와 제목을 출력하는 함수
    """
    st.markdown(
        f"""
        <div>
            <span class="step-header">{step_num}</span>
            <div class="step-title">{title}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def reset_analyzer_state():
    """
    계약 유형 라디오 버튼 변경 시 이전 입력 텍스트와 판독 결과를 초기화하는 콜백 함수
    """
    st.session_state["clause_input_text"] = ""
    st.session_state["analysis_result"] = None


def get_sample_clauses(contract_type: str) -> str:
    """
    선택된 계약 유형에 따라 시연용 대표 독소조항 및 일반 특약 예시 문구를 반환하는 함수
    """
    if contract_type == "전월세 임대차 계약서":
        return (
            "특약1: 임대차 기간 만료 시 다음 세입자가 구해져야 보증금을 반환하며, 보증금 반환 지연에 대한 책임을 지지 않는다.\n"
            "특약2: 거주 중 발생하는 보일러, 누수 등 모든 수리 비용은 전액 임차인이 부담한다.\n"
            "특약3: 임대인의 대출 문제로 인해 계약 기간 동안 전입신고 금지에 합의한다.\n"
            "특약4: 실내 흡연 및 반려동물 사육은 금지하며, 퇴실 시 기본적인 생활 청소를 완료한다."
        )
    else:
        return (
            "제4조: 계약기간은 6개월로 하며, 최초 3개월은 수습기간으로 정하여 최저임금의 80%만 지급한다.\n"
            "제7조: 근로자가 사전 통보 없이 무단퇴사 할 경우 손해배상 위약금 100만 원을 급여 공제한다.\n"
            "제9조: 시급에는 주휴수당 포함 간주하며 별도의 주휴수당 미지급에 동의한다.\n"
            "제10조: 근무 중 지급받은 유니폼 및 비품은 퇴사 시 원상태로 반납한다."
        )


def analyze_single_clause(contract_type: str, clause_text: str) -> dict:
    """
    단일 계약서 조항을 입력받아 문맥 조건과 복합 위반 여부를 검사하고
    4단계 분석 결과(위험도, 요약, 법령 근거, 수정 표준 문구)를 반환하는 함수
    """
    matched_rules = []
    rules = TOXIC_CLAUSE_RULES.get(contract_type, [])

    for rule in rules:
        has_keyword = any(kw in clause_text for kw in rule["keywords"])
        has_negative_context = True
        if "negative_context" in rule:
            has_negative_context = any(neg in clause_text for neg in rule["negative_context"])

        if has_keyword and has_negative_context:
            matched_rules.append(rule)

    if not matched_rules:
        return {
            "입력 조항 원문": clause_text,
            "위험도 판정": "주의",
            "쉬운 요약": "특정 법령 위반 키워드가 탐지되지 않았으나 계약 전 표준계약서와 대조 확인이 필요합니다.",
            "관련 법령 근거": "민법 제103조 및 약관의 규제에 관한 법률 제6조(신의성실 원칙 위반 공정성 상실 조항 무효)",
            "수정 요구 표준 문구": "본 조항은 상호 협의 하에 관련 법령(주택임대차보호법 또는 근로기준법)이 정하는 기준에 따르기로 한다."
        }

    risk_priority = {"매우 위험": 3, "위험": 2, "주의": 1}
    highest_level = max(matched_rules, key=lambda r: risk_priority[r["level"]])["level"]

    merged_summary = " / ".join(dict.fromkeys(r["summary"] for r in matched_rules))
    merged_law = " / ".join(dict.fromkeys(r["law"] for r in matched_rules))
    merged_fix = " ".join(dict.fromkeys(r["fix"] for r in matched_rules))

    return {
        "입력 조항 원문": clause_text,
        "위험도 판정": highest_level,
        "쉬운 요약": merged_summary,
        "관련 법령 근거": merged_law,
        "수정 요구 표준 문구": merged_fix
    }


def analyze_multiple_clauses(contract_type: str, raw_text: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    줄바꿈으로 구분된 여러 조항을 개별 분리하여 일괄 판독하고,
    위험도 등급별 집계 요약 DataFrame과 4단계 상세 판독 결과 DataFrame을 반환하는 함수
    """
    clauses = [line.strip() for line in raw_text.split("\n") if line.strip()]
    total_count = len(clauses)

    progress_bar = st.progress(0)
    results_list = []

    with st.status("입력하신 조항을 법령 데이터베이스와 대조 분석하고 있습니다...", expanded=True) as status:
        for idx, clause in enumerate(clauses):
            st.write(f"조항 {idx + 1} / {total_count} 정밀 대조 중")
            analyzed_item = analyze_single_clause(contract_type, clause)
            results_list.append(analyzed_item)

            progress_bar.progress((idx + 1) / total_count)
            time.sleep(0.12)

        status.update(label="모든 조항의 독소조항 판독이 완료되었습니다. 아래 결과를 확인하세요.", state="complete", expanded=False)

    detail_df = pd.DataFrame(results_list)

    risk_levels = ["매우 위험", "위험", "주의"]
    summary_data = []
    for level in risk_levels:
        count = int((detail_df["위험도 판정"] == level).sum())
        summary_data.append({"위험도 등급": level, "탐지 건수": count})

    summary_df = pd.DataFrame(summary_data)
    return summary_df, detail_df


def build_revision_request_text(contract_type: str, detail_df: pd.DataFrame) -> str:
    """
    판독된 결과에서 수정 요구 표준 문구들을 모아서 계약 상대방 전달용 공식 요청문 텍스트를 생성하는 함수
    """
    target_party = "임대인(공인중개사)" if contract_type == "전월세 임대차 계약서" else "사용자(사업주)"
    header = (
        f"[계약서 특약 및 조항 수정 요청서]\n"
        f"수신: {target_party} 귀하\n\n"
        f"원활하고 공정한 계약 체결을 위해, 아래 조항에 대하여 관련 법령에 부합하는 표준 문구로 수정을 정중히 요청드립니다.\n"
    )

    body_lines = []
    for idx, row in detail_df.iterrows():
        body_lines.append(
            f"\n{idx + 1}. 기존 조항: {row['입력 조항 원문']}\n"
            f"   - 판정 등급: {row['위험도 판정']}\n"
            f"   - 수정 제안 문구: {row['수정 요구 표준 문구']}"
        )

    footer = "\n\n위 수정 사항을 반영하여 상호 신뢰 속에 계약을 진행하고자 합니다. 검토 부탁드립니다."
    return header + "".join(body_lines) + footer


def render_clause_detail_cards(detail_df: pd.DataFrame):
    """
    판독된 개별 조항마다 위반 사유와 핵심 법령 키워드를 컬러 배지로 정돈해 보여주는 상세 카드 출력 함수
    """
    for idx, row in detail_df.iterrows():
        level = row["위험도 판정"]
        preview = row["입력 조항 원문"][:44] + ("..." if len(row["입력 조항 원문"]) > 44 else "")
        header_label = f"조항 {idx + 1} | 판정: {level} | {preview}"

        with st.expander(header_label, expanded=(level in ["매우 위험", "위험"])):
            if level == "매우 위험":
                st.markdown(
                    f"<div>판정 결과: <span class='kw-danger'>{level}</span> — 강행규정 위반 소지가 매우 높으므로 반드시 삭제 또는 수정해야 합니다.</div>",
                    unsafe_allow_html=True
                )
            elif level == "위험":
                st.markdown(
                    f"<div>판정 결과: <span class='kw-warn'>{level}</span> — 임차인 또는 근로자에게 일방적으로 불리한 약정이므로 수정을 요구하세요.</div>",
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    f"<div>판정 결과: <span class='kw-accent'>{level}</span> — 주요 법령 위반 키워드는 없으나 표준계약서와 한 번 더 대조하세요.</div>",
                    unsafe_allow_html=True
                )

            st.markdown("---")
            st.markdown(f"**1. 입력 조항 원문:** {row['입력 조항 원문']}")
            st.markdown(f"**2. 쉬운 요약:** {row['쉬운 요약']}")
            st.markdown(
                f"<div><strong>3. 관련 법령 근거:</strong> <span class='kw-accent'>{row['관련 법령 근거']}</span></div>",
                unsafe_allow_html=True
            )
            st.markdown(f"**4. 수정 요구 표준 문구:** {row['수정 요구 표준 문구']}")


def render_menu1_analyzer():
    """
    메뉴 1: 계약서 독소조항 판독기 화면을 출력하는 함수
    """
    st.subheader("01. 계약서 독소조항 판독기")

    render_guide_box(
        "이용 방법 안내 (3단계로 바로 점검하세요)",
        "먼저 <span class='kw-accent'>계약서 유형</span>을 선택한 뒤, 입력창에 특약이나 의심되는 조항을 한 줄씩 입력하세요. "
        "입력할 문구가 없다면 <span class='kw-accent'>시연용 예시 문구 자동 채우기</span> 버튼으로 바로 체험할 수 있습니다. "
        "판독 실행을 누르면 <span class='kw-danger'>위험도 분석</span>과 상대방 전달용 <span class='kw-accent'>수정 요청서</span>가 자동 생성됩니다."
    )

    if "clause_input_text" not in st.session_state:
        st.session_state["clause_input_text"] = ""
    if "analysis_result" not in st.session_state:
        st.session_state["analysis_result"] = None

    render_step_label("STEP 1", "점검할 계약서 유형을 선택하세요")
    contract_type = st.radio(
        "계약 유형 선택",
        options=["전월세 임대차 계약서", "근로계약서"],
        horizontal=True,
        label_visibility="collapsed",
        on_change=reset_analyzer_state
    )

    st.divider()

    render_step_label("STEP 2", "계약서 특약 또는 조항 문구를 입력하세요")
    col_info, col_btn = st.columns([2.2, 1])
    with col_info:
        st.caption("여러 조항을 한 번에 검사하려면 엔터(줄바꿈)로 구분해 입력해 주세요.")
    with col_btn:
        if st.button("시연용 예시 문구 자동 채우기", use_container_width=True):
            st.session_state["clause_input_text"] = get_sample_clauses(contract_type)
            st.session_state["analysis_result"] = None

    input_text = st.text_area(
        "계약서 특약 및 조항 입력",
        value=st.session_state["clause_input_text"],
        height=165,
        label_visibility="collapsed",
        placeholder="여기에 계약서 특약이나 근로조건 조항을 붙여넣으세요.\n예시: 임대차 기간 만료 시 다음 세입자가 구해져야 보증금을 반환한다."
    )
    st.session_state["clause_input_text"] = input_text

    st.divider()

    render_step_label("STEP 3", "버튼을 눌러 법령 위반 여부와 수정 문구를 확인하세요")
    if st.button("독소조항 판독 실행", type="primary", use_container_width=True):
        if not input_text.strip():
            st.error("분석할 계약서 조항을 입력해 주세요.")
            st.session_state["analysis_result"] = None
            return

        st.divider()
        summary_df, detail_df = analyze_multiple_clauses(contract_type, input_text)
        st.session_state["analysis_result"] = {
            "contract_type": contract_type,
            "summary_df": summary_df,
            "detail_df": detail_df
        }

    if st.session_state["analysis_result"] is not None:
        result_bundle = st.session_state["analysis_result"]
        summary_df = result_bundle["summary_df"]
        detail_df = result_bundle["detail_df"]
        saved_type = result_bundle["contract_type"]

        st.divider()
        st.markdown("### 판독 결과 리포트")

        st.markdown("#### 1) 위험도 등급별 집계 요약")
        col1, col2, col3 = st.columns(3)
        col1.metric("매우 위험 (강행규정 위반)", f"{summary_df.loc[0, '탐지 건수']} 건")
        col2.metric("위험 (불리한 약정)", f"{summary_df.loc[1, '탐지 건수']} 건")
        col3.metric("주의 (표준계약 대조 필요)", f"{summary_df.loc[2, '탐지 건수']} 건")
        st.dataframe(summary_df, use_container_width=True, hide_index=True)

        st.divider()

        st.markdown("#### 2) 조항별 4단계 상세 판독 결과")
        st.caption("전체 요약 표와 함께 아래 조항별 심층 카드를 펼쳐 핵심 법령 근거와 수정 표준 문구를 확인하세요.")
        st.dataframe(detail_df, use_container_width=True, hide_index=True)
        render_clause_detail_cards(detail_df)

        st.divider()

        st.markdown("#### 3) 계약 상대방 전달용 수정 요구 표준 문구")
        st.caption("아래 문구를 전체 복사하여 공인중개사, 임대인 또는 사업주에게 메시지나 이메일로 전달하세요.")
        request_text = build_revision_request_text(saved_type, detail_df)
        st.text_area(
            "수정 요청서 전문",
            value=request_text,
            height=220,
            label_visibility="collapsed"
        )

        csv_data = detail_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="판독 결과 전체 CSV 파일로 저장하기",
            data=csv_data,
            file_name=f"독소조항_판독결과_{saved_type}.csv",
            mime="text/csv",
            use_container_width=True
        )


def render_menu2_guide():
    """
    메뉴 2: 청년 다빈도 피해 사례 및 판독 기준 안내 화면을 출력하는 함수
    """
    st.subheader("02. 청년 다빈도 피해 사례 및 판독 기준 안내")

    render_guide_box(
        "계약 전 반드시 알아야 할 핵심 법령 가이드",
        "대한민국 민법과 특별법에는 당사자끼리 합의했더라도 효력이 없는 <span class='kw-danger'>강행규정</span>이 존재합니다. "
        "특히 <span class='kw-accent'>주택임대차보호법 제10조</span>와 <span class='kw-accent'>근로기준법 제15조</span>에 따라 "
        "임차인이나 근로자에게 법 기준보다 불리하게 작성된 특약은 서명했더라도 <span class='kw-danger'>법적 무효</span>를 주장할 수 있습니다."
    )

    filter_category = st.radio(
        "조회할 계약 분야 선택",
        options=["전체 보기", "전월세 임대차 계약서", "근로계약서"],
        horizontal=True
    )

    comprehensive_cases = [
        {
            "계약 구분": "전월세 임대차 계약서",
            "독소조항 유형": "전입신고 및 확정일자 금지 특약",
            "판독 등급": "매우 위험",
            "핵심 키워드": "전입신고 금지, 확정일자 불가",
            "관련 법령": "주택임대차보호법 제3조(대항력), 제10조(강행규정)",
            "실제 피해 사례 문구": "임대인의 세금 및 대출 문제로 잔금일 이후 3개월간 전입신고를 하지 않기로 한다.",
            "법적 효력 및 대처법": "대항력과 우선변제권을 박탈하는 강행규정 위반 특약으로 무효입니다. 잔금 당일 즉시 전입신고와 확정일자를 완료해야 보증금을 지킬 수 있습니다."
        },
        {
            "계약 구분": "전월세 임대차 계약서",
            "독소조항 유형": "전세보증금 반환보증 가입 제한 특약",
            "판독 등급": "매우 위험",
            "핵심 키워드": "보증보험 불가, 가입 협조 불가",
            "관련 법령": "민간임대주택에 관한 특별법 제49조, 주택임대차보호법 제10조",
            "실제 피해 사례 문구": "임차인은 전세보증금 반환보증 보험에 가입하지 않으며 임대인은 관련 서류를 제공하지 않는다.",
            "법적 효력 및 대처법": "전세사기 예방의 핵심 안전장치를 차단하는 불공정 특약입니다. 계약 시 '임대인 귀책으로 보증보험 가입 불가 시 계약 무효 및 계약금 반환' 특약을 반드시 넣어야 합니다."
        },
        {
            "계약 구분": "전월세 임대차 계약서",
            "독소조항 유형": "후속 세입자 입주 조건부 보증금 반환",
            "판독 등급": "위험",
            "핵심 키워드": "다음 세입자, 보증금 반환 지연",
            "관련 법령": "주택임대차보호법 제3조, 민법 제536조(동시이행 의무)",
            "실제 피해 사례 문구": "계약 만기 시 다음 세입자가 구해져야 보증금을 돌려주며, 지연 이자는 지급하지 않는다.",
            "법적 효력 및 대처법": "만기일 보증금 반환은 임대인의 무조건적 의무입니다. 만기 후에도 반환하지 않으면 임차권등기명령 신청 및 지연손해금(연 5~12%) 청구가 가능합니다."
        },
        {
            "계약 구분": "전월세 임대차 계약서",
            "독소조항 유형": "주요 시설물 노후 수리비 임차인 전가",
            "판독 등급": "위험",
            "핵심 키워드": "모든 수리, 보일러, 누수, 원상복구 전액",
            "관련 법령": "민법 제623조(임대인의 목적물 수선의무)",
            "실제 피해 사례 문구": "입주 후 발생하는 보일러 고장, 배관 누수, 결로 등 모든 수리 비용은 임차인이 전액 부담한다.",
            "법적 효력 및 대처법": "전구·건전지 등 단순 소모품을 제외한 주요 설비의 노후 수선 의무는 임대인에게 있습니다. 입주 당일 집 내부 상태를 사진·영상으로 촬영해 두는 것이 안전합니다."
        },
        {
            "계약 구분": "전월세 임대차 계약서",
            "독소조항 유형": "임대인 지위 승계(매매) 시 임차인 해지권 박탈",
            "판독 등급": "위험",
            "핵심 키워드": "집주인 변경, 이의 제기 금지",
            "관련 법령": "주택임대차보호법 제3조 제4항 및 대법원 판례",
            "실제 피해 사례 문구": "임대차 기간 중 목적물이 매매되어 집주인이 변경되더라도 임차인은 어떠한 이의도 제기할 수 없다.",
            "법적 효력 및 대처법": "대법원 판례상 임차인은 집주인이 바뀔 때 승계를 원치 않으면 계약을 해지하고 기존 임대인에게 보증금 반환을 요구할 권리가 있습니다."
        },
        {
            "계약 구분": "근로계약서",
            "독소조항 유형": "1년 미만 단기 계약 수습기간 최저임금 감액",
            "판독 등급": "위험",
            "핵심 키워드": "수습, 80%, 최저임금 감액",
            "관련 법령": "최저임금법 제5조 제2항(수습 감액 제한)",
            "실제 피해 사례 문구": "근로계약 기간은 6개월로 하며, 수습 3개월 동안은 최저임금의 80%만 지급한다.",
            "법적 효력 및 대처법": "1년 미만 계약은 수습 감액 자체가 불법이며, 1년 이상 계약이라도 최대 10%(90% 지급)까지만 감액할 수 있습니다. 차액은 노동청 임금체불 진정으로 전액 받을 수 있습니다."
        },
        {
            "계약 구분": "근로계약서",
            "독소조항 유형": "무단퇴사 시 손해배상 위약금 및 급여 공제",
            "판독 등급": "위험",
            "핵심 키워드": "무단퇴사, 손해배상, 급여 공제, 위약금",
            "관련 법령": "근로기준법 제20조(위약 예정 금지), 제43조(전액불 원칙)",
            "실제 피해 사례 문구": "퇴사 1개월 전 미통보 및 무단결근 시 위약금 100만 원을 급여에서 공제한다.",
            "법적 효력 및 대처법": "미리 손해배상액을 정해두는 위약 예정과 임금에서 일방적으로 돈을 제하는 공제는 명백한 형사처벌 대상입니다. 일한 날짜만큼의 임금은 100% 지급받아야 합니다."
        },
        {
            "계약 구분": "근로계약서",
            "독소조항 유형": "주휴수당 미지급 또는 시급 포함 간주 합의",
            "판독 등급": "위험",
            "핵심 키워드": "주휴수당 미지급, 주휴수당 포함 간주",
            "관련 법령": "근로기준법 제55조(유급주휴일), 제15조(법 미달 무효)",
            "실제 피해 사례 문구": "본 시급에는 주휴수당이 포함된 것으로 간주하며, 퇴직 시 별도 주휴수당을 청구하지 않는다.",
            "법적 효력 및 대처법": "1주 소정근로시간이 15시간 이상이고 개근했다면 주휴수당은 법정 필수 지급 항목입니다. 미지급 합의서를 썼더라도 법적 효력이 없습니다."
        },
        {
            "계약 구분": "근로계약서",
            "독소조항 유형": "연장·야간 근로 가산수당 미지급 포괄임금",
            "판독 등급": "위험",
            "핵심 키워드": "포괄임금, 연장근로수당 포함, 추가수당 없음",
            "관련 법령": "근로기준법 제56조(연장·야간·휴일 근로 가산수당)",
            "실제 피해 사례 문구": "업무 특성상 발생하는 모든 연장·야간 근로는 기본급에 포함된 것으로 보아 추가 수당을 지급하지 않는다.",
            "법적 효력 및 대처법": "5인 이상 사업장에서 1일 8시간, 1주 40시간을 초과해 근무하거나 야간(22시~06시) 근무 시 통상임금의 50% 가산수당을 반드시 별도 지급해야 합니다."
        },
        {
            "계약 구분": "근로계약서",
            "독소조항 유형": "근로계약서 미교부 및 프리랜서(3.3%) 위장 계약",
            "판독 등급": "위험",
            "핵심 키워드": "사업소득세 3.3%, 프리랜서 위장",
            "관련 법령": "근로기준법 제17조(근로조건 명시), 제114조(벌칙)",
            "실제 피해 사례 문구": "본 계약은 근로계약이 아닌 프리랜서 위탁계약으로 체결하며 4대 보험 대신 사업소득세 3.3%를 공제한다.",
            "법적 효력 및 대처법": "사업주의 지휘·감독을 받으며 출퇴근 시간이 정해져 일한다면 형식과 무관하게 근로기준법상 근로자입니다. 주휴수당, 퇴직금, 연차수당을 모두 청구할 수 있습니다."
        }
    ]

    full_df = pd.DataFrame(comprehensive_cases)
    if filter_category != "전체 보기":
        filtered_df = full_df[full_df["계약 구분"] == filter_category].reset_index(drop=True)
    else:
        filtered_df = full_df

    st.markdown("#### 1) 법령 기반 독소조항 판독 기준표")
    summary_cols = ["계약 구분", "독소조항 유형", "판독 등급", "핵심 키워드", "관련 법령"]
    st.dataframe(filtered_df[summary_cols], use_container_width=True, hide_index=True)

    st.divider()

    st.markdown("#### 2) 실제 악용 계약 문구 및 법적 대처법 심층 해설")
    st.caption("계약서에서 아래 빨간색 문구와 비슷한 표현을 발견했다면 파란색 법령 근거를 들어 수정을 요구하세요.")

    for idx, row in filtered_df.iterrows():
        badge_class = "kw-danger" if row["판독 등급"] == "매우 위험" else "kw-warn"
        st.markdown(
            f"""
            <div class="case-card">
                <div class="case-card-header">
                    [{row['계약 구분']}] {row['독소조항 유형']} &nbsp;
                    <span class="{badge_class}">{row['판독 등급']}</span>
                </div>
                <div style="margin-bottom: 10px;">
                    <strong>적용 법령:</strong> <span class="kw-accent">{row['관련 법령']}</span>
                </div>
                <div class="case-bad-box">
                    <strong>실제 계약서 악용 예시:</strong> "{row['실제 피해 사례 문구']}"
                </div>
                <div class="case-good-box">
                    <strong>법적 효력 및 청년 대처법:</strong> {row['법적 효력 및 대처법']}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.divider()

    st.markdown("#### 3) 피해 발생 시 즉시 도움받을 수 있는 공공 구제 기관")
    help_desk_df = pd.DataFrame([
        {
            "피해 분야": "전월세 보증금·임대차 분쟁",
            "기관명": "대한법률구조공단 / 주택임대차분쟁조정위원회",
            "연락처": "국번없이 132",
            "지원 내용": "무료 법률 상담, 임차권등기명령 및 보증금 반환 소송 지원"
        },
        {
            "피해 분야": "전세사기 의심 및 보증보험 상담",
            "기관명": "HUG 주택도시보증공사 전세피해지원센터",
            "연락처": "1533-8119",
            "지원 내용": "전세피해 확인서 발급, 긴급 주거 및 금융 지원 연계"
        },
        {
            "피해 분야": "임금체불·주휴수당·최저임금 위반",
            "기관명": "고용노동부 고객상담센터 (관할 지방고용노동청)",
            "연락처": "국번없이 1350",
            "지원 내용": "임금체불 진정 접수, 사업주 시정명령 및 체불임금 권리구제"
        },
        {
            "피해 분야": "청소년·대학생 아르바이트 권익 보호",
            "기관명": "청소년근로권익센터",
            "연락처": "1644-3119",
            "지원 내용": "공인노무사 무료 1:1 상담 및 사업주 대상 권리구제 대행"
        }
    ])
    st.dataframe(help_desk_df, use_container_width=True, hide_index=True)


def render_menu3_checklist():
    """
    메뉴 3: 표준 계약서 핵심 체크리스트 화면을 출력하는 함수
    """
    st.subheader("03. 표준 계약서 핵심 체크리스트")

    render_guide_box(
        "도장 찍기 전 최종 점검 가이드",
        "판독기를 통해 특약 검토를 마쳤다면, 서명 직전에 아래 <span class='kw-accent'>필수 확인 항목</span>을 하나씩 점검하세요. "
        "체크하지 못한 항목은 하단에 <span class='kw-danger'>미확인 필수 점검 항목</span>으로 자동 정리되므로 계약 당일 현장에서 바로 확인할 수 있습니다."
    )

    checklist_type = st.radio(
        "점검할 계약서 종류 선택",
        options=["전월세 임대차 계약서", "근로계약서"],
        horizontal=True,
        key="checklist_radio"
    )

    if checklist_type == "전월세 임대차 계약서":
        items = [
            "등기부등본을 발급하여 계약 당사자와 실제 소유자(임대인)가 일치하는지 확인하였다.",
            "등기부등본 을구의 근저당권(융자) 금액과 보증금 합계가 주택 시세의 70% 이하인지 확인하였다.",
            "국토교통부 주택임대차표준계약서 양식을 사용하였는지 확인하였다.",
            "잔금 지급 당일 즉시 전입신고 및 확정일자를 받을 수 있는 조건인지 확인하였다.",
            "건축물대장을 통해 위반건축물(불법 증축 등) 여부가 없는지 확인하였다.",
            "임대인의 국세 및 지방세 체납 여부를 확인하거나 미납세금 열람에 동의를 받았다."
        ]
    else:
        items = [
            "고용노동부 표준근로계약서 양식을 작성하고 1부를 직접 교부받았는지 확인하였다.",
            "시급이 당해 연도 법정 최저임금 이상으로 명시되어 있는지 확인하였다.",
            "근무일, 소정근로시간, 휴게시간(4시간 근무 시 30분 이상)이 명확히 기재되어 있는지 확인하였다.",
            "주 15시간 이상 근무 시 주휴수당 지급 기준이 명확히 안내되었는지 확인하였다.",
            "임금 지급일과 지급 방법(근로자 본인 명의 계좌 직접 입금)이 명시되어 있는지 확인하였다.",
            "1년 미만 단기 계약임에도 수습기간 급여 감액 조항이 포함되어 있지 않은지 확인하였다."
        ]

    st.divider()

    checked_count = 0
    unchecked_items = []

    for idx, item in enumerate(items):
        is_checked = st.checkbox(item, key=f"{checklist_type}_chk_{idx}")
        if is_checked:
            checked_count += 1
        else:
            unchecked_items.append(item)

    total_items = len(items)
    completion_rate = int((checked_count / total_items) * 100)

    st.divider()
    st.markdown(
        f"<div style='margin-bottom: 10px;'>현재 점검 달성률: <span class='kw-accent'>{completion_rate}% ({checked_count} / {total_items} 항목 완료)</span></div>",
        unsafe_allow_html=True
    )
    st.progress(completion_rate / 100)

    if completion_rate == 100:
        st.success("모든 필수 확인 항목을 점검하였습니다. 안전한 계약 진행이 가능합니다.")
    else:
        st.warning(f"아직 확인하지 않은 항목이 {len(unchecked_items)}건 있습니다. 서명 전 아래 항목을 반드시 점검하세요.")
        unchecked_df = pd.DataFrame({"미확인 필수 점검 항목": unchecked_items})
        st.dataframe(unchecked_df, use_container_width=True, hide_index=True)


def main():
    """
    프로그램의 메인 실행 함수: 페이지 기본 설정, 세련된 테마 및 카드형 사이드바 3개 메뉴 라우팅 담당
    """
    st.set_page_config(
        page_title="전월세 및 근로계약서 독소조항 판독기",
        layout="centered"
    )
    apply_custom_ui_style()

    st.markdown('<div class="main-hero-title">전월세·근로계약서 독소조항 판독기</div>', unsafe_allow_html=True)
    st.markdown(
        '<p class="main-hero-sub">사회초년생과 대학생을 위한 계약서 <span class="kw-accent">법령 기반 사전 진단</span> 및 <span class="kw-accent">표준 수정 요청서</span> 자동 생성 서비스</p>',
        unsafe_allow_html=True
    )
    st.divider()

    with st.sidebar:
        st.markdown("### 서비스 메뉴")
        st.caption("원하는 단계의 메뉴 카드를 클릭하세요.")

        menu_options = [
            "01. 계약서 독소조항 판독기\n(특약 입력 및 수정 문구 생성)",
            "02. 청년 다빈도 피해 사례 안내\n(10대 사례 비교 및 구제 기관)",
            "03. 표준 계약서 핵심 체크리스트\n(서명 직전 필수 항목 최종 점검)"
        ]

        selected_menu = st.radio(
            "메뉴 선택",
            options=menu_options,
            label_visibility="collapsed"
        )

        st.divider()
        st.markdown("**권장 이용 순서**")
        st.caption(
            "1단계: 02번 메뉴에서 대표 독소조항 사례 학습\n\n"
            "2단계: 01번 메뉴에 내 계약서 조항을 입력해 정밀 판독 및 수정 요청서 확보\n\n"
            "3단계: 계약 당일 03번 체크리스트로 최종 확인 후 서명"
        )

    if selected_menu.startswith("01."):
        render_menu1_analyzer()
    elif selected_menu.startswith("02."):
        render_menu2_guide()
    elif selected_menu.startswith("03."):
        render_menu3_checklist()


if __name__ == "__main__":
    main()