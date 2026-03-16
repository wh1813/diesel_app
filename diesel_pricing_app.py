import streamlit as st

st.set_page_config(
    page_title="居间方收益分析系统",
    layout="centered",
)

# ============================
# 页面标题
# ============================
st.markdown(
    "<h2 style='text-align:center; color:#333;'>⛽ 柴油折扣 & 居间收益分析（居间方专用）</h2>",
    unsafe_allow_html=True
)
st.markdown(
    "<p style='text-align:center; color:#666;'>实时计算折扣价、居间费、资方成本与居间收益，并支持反推计算</p>",
    unsafe_allow_html=True
)

# ============================
# 输入区
# ============================
st.sidebar.header("基础参数")

base_price = st.sidebar.number_input("基准价（元/吨）", value=8150.0, step=10.0)
discount = st.sidebar.slider("折扣系数", 0.80, 1.00, 0.90, 0.005)
purchase_qty = st.sidebar.number_input("采购量（吨）", value=200000, step=1000)

st.sidebar.header("居间费设置")
fee_mode = st.sidebar.selectbox(
    "居间费模式",
    ["按点位 (%)", "按吨固定单价 (元/吨)", "混合模式（固定+点位）"]
)

point_rate = st.sidebar.number_input("居间点位（%）", value=1.0, step=0.1) / 100
fixed_fee = st.sidebar.number_input("固定居间费（元/吨）", value=2.0, step=0.5)
extra_point = st.sidebar.number_input("混合模式额外点位（%）", value=0.2, step=0.1) / 100

# ============================
# 基础计算逻辑
# ============================
discount_price = base_price * discount

# 居间费单价
if fee_mode == "按点位 (%)":
    fee_per_ton = discount_price * point_rate
elif fee_mode == "按吨固定单价 (元/吨)":
    fee_per_ton = fixed_fee
else:
    fee_per_ton = fixed_fee + discount_price * extra_point

# 居间方总收益
total_fee = fee_per_ton * purchase_qty

# 资方成本
final_cost_per_ton = discount_price + fee_per_ton
final_cost_total = final_cost_per_ton * purchase_qty

# 性价比
value_ratio = discount_price / final_cost_per_ton

# ============================
# 居间方收益（重点突出）
# ============================
st.markdown(
    f"""
    <div style="
        background-color:#e8f5e9;
        padding:20px;
        border-radius:10px;
        text-align:center;
        margin-bottom:20px;
        border:1px solid #c8e6c9;
    ">
        <h3 style="color:#2e7d32;">💰 居间总收益：{total_fee:,.2f} 元</h3>
        <p style="color:#388e3c; font-size:18px;">（居间费单价：{fee_per_ton:.2f} 元/吨）</p>
    </div>
    """,
    unsafe_allow_html=True
)

# ============================
# 详细指标
# ============================
st.subheader("📊 详细指标")

st.metric("折扣价（元/吨）", f"{discount_price:,.2f}")
st.metric("资方最终成本（元/吨）", f"{final_cost_per_ton:,.2f}")
st.metric("资方总成本（元）", f"{final_cost_total:,.2f}")
st.metric("性价比（折扣价 / 最终成本）", f"{value_ratio:.4f}")
st.metric("采购量（吨）", f"{purchase_qty:,}")

st.markdown("---")

# ============================
# 🔧 1）反推折扣：给定资方成本 → 求折扣
# ============================
st.subheader("🔧 反推折扣：输入资方能接受的成本 → 自动计算折扣")

target_cost = st.number_input("资方可接受的最终成本（元/吨）", value=final_cost_per_ton, step=10.0)

def solve_discount_for_cost(target_cost):
    # final_cost = base_price * d + fee(d)
    # 根据不同模式反推
    if fee_mode == "按点位 (%)":
        # final_cost = base_price*d + base_price*d*point_rate
        # final_cost = base_price*d*(1 + point_rate)
        return target_cost / (base_price * (1 + point_rate))
    elif fee_mode == "按吨固定单价 (元/吨)":
        # final_cost = base_price*d + fixed_fee
        return (target_cost - fixed_fee) / base_price
    else:
        # final_cost = base_price*d + fixed_fee + base_price*d*extra_point
        return (target_cost - fixed_fee) / (base_price * (1 + extra_point))

rev_discount = solve_discount_for_cost(target_cost)

st.write(f"👉 **反推折扣系数：{rev_discount:.4f}**")

st.markdown("---")

# ============================
# 🔧 2）反推居间费：给定资方成本 → 求你能收多少
# ============================
st.subheader("🔧 反推居间费：输入资方成本 → 自动算你能收多少居间费")

target_cost2 = st.number_input("资方目标成本（元/吨）", value=final_cost_per_ton, step=10.0)

discount_price_now = base_price * discount

if fee_mode == "按点位 (%)":
    max_point = (target_cost2 / discount_price_now) - 1
    st.write(f"👉 你最多能收 **{max_point*100:.3f}% 点位**")
elif fee_mode == "按吨固定单价 (元/吨)":
    max_fixed = target_cost2 - discount_price_now
    st.write(f"👉 你最多能收 **{max_fixed:.2f} 元/吨**")
else:
    # fixed + discount_price * extra_point = target_cost - discount_price
    max_extra = (target_cost2 - discount_price_now - fixed_fee) / discount_price_now
    st.write(f"👉 你最多能收 **额外点位 {max_extra*100:.3f}%**")

st.markdown("---")

# ============================
# 🔧 3）资方成本不能超过 X 时，你收益最大化
# ============================
st.subheader("🔧 成本约束下的收益最大化")

max_cost_limit = st.number_input("资方成本上限（元/吨）", value=final_cost_per_ton, step=10.0)

# 你能收的最大居间费单价
max_fee_per_ton = max_cost_limit - discount_price

if max_fee_per_ton < 0:
    st.error("❌ 资方成本上限太低，无法成交")
else:
    max_total_fee = max_fee_per_ton * purchase_qty
    st.success(f"👉 在资方成本不超过 {max_cost_limit:.2f} 元/吨时：")
    st.write(f"- 你最多能收：**{max_fee_per_ton:.2f} 元/吨**")
    st.write(f"- 你的最大收益：**{max_total_fee:,.2f} 元**")
