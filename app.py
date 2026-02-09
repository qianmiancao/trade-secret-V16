import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import io
import qrcode
import random
import string
from PIL import Image

# --- 1. 初始化系统数据库 ---
def init_system():
    if 'users_db' not in st.session_state:
        st.session_state.users_db = pd.DataFrame([
            {"用户名": "admin", "密码": "123", "姓名": "管理员", "角色": "管理员"},
            {"用户名": "user1", "密码": "123", "姓名": "张员工", "角色": "普通员工"}
        ])
    if 'secret_db' not in st.session_state:
        st.session_state.secret_db = pd.DataFrame(columns=[
            "秘点编号", "载体编号", "信息名称", "载体名称", "申请人", "审批人", 
            "密级", "保密措施", "保密起期", "保密止期", "存证状态", "审批状态"
        ])
    if 'loan_db' not in st.session_state:
        st.session_state.loan_db = pd.DataFrame(columns=[
            "单号", "秘点编号", "信息名称", "借阅人", "状态", "申请时间", "预计归还", "实际归还"
        ])
    if 'flow_logs' not in st.session_state:
        st.session_state.flow_logs = pd.DataFrame(columns=["秘点编号", "时间", "操作员", "环节", "详情"])

init_system()

# --- 2. 工具函数 ---
def add_log(sid, action, detail):
    new_log = {"秘点编号": sid, "时间": datetime.now().strftime("%Y-%m-%d %H:%M"), 
               "操作员": st.session_state.user_info['姓名'], "环节": action, "详情": detail}
    st.session_state.flow_logs = pd.concat([st.session_state.flow_logs, pd.DataFrame([new_log])], ignore_index=True)

def gen_id(prefix):
    """生成 ZT-时间-数字 或 TS-时间-数字 格式"""
    date_str = datetime.now().strftime("%Y%m%d%H%M")
    rand_num = random.randint(100, 999)
    return f"{prefix}-{date_str}-{rand_num}"

# --- 3. 登录逻辑 ---
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.title("🛡️ 商密全生命周期数字化平台")
    with st.form("login"):
        u = st.text_input("用户名")
        p = st.text_input("密码", type="password")
        if st.form_submit_button("安全登录"):
            match = st.session_state.users_db[(st.session_state.users_db["用户名"] == u) & (st.session_state.users_db["密码"] == p)]
            if not match.empty:
                st.session_state.logged_in = True
                st.session_state.user_info = match.iloc[0].to_dict()
                st.rerun()
            else: st.error("登录失败")
    st.stop()

# --- 4. 导航 ---
user = st.session_state.user_info
st.sidebar.title(f"👤 {user['姓名']}")
menu = st.sidebar.radio("功能模块", ["资产盘点与申请", "定密审批中心", "数字化台账", "借阅申请与审批", "归还确认管理", "标识生成与溯源", "历史审计检索"])

if st.sidebar.button("安全登出"):
    st.session_state.logged_in = False
    st.rerun()

# --- 5. 模块开发 ---

# A. 资产盘点与申请
if menu == "资产盘点与申请":
    st.header("🔍 资产盘点与定密申请")
    
    with st.expander("🛠️ 自动编号生成器", expanded=True):
        c1, c2 = st.columns(2)
        if c1.button("生成秘点编号(TS)"): st.session_state.ts_id = gen_id("TS")
        if c2.button("生成载体编号(ZT)"): st.session_state.zt_id = gen_id("ZT")
        curr_ts = st.text_input("当前秘点编号", value=st.session_state.get('ts_id', ""))
        curr_zt = st.text_input("当前载体编号", value=st.session_state.get('zt_id', ""))

    with st.form("apply_form"):
        s_name = st.text_input("信息/秘点名称")
        c_name = st.text_input("载体名称")
        
        st.subheader("量化定密模型打分")
        sc1, sc2, sc3, sc4 = st.columns(4)
        cv = sc1.slider("优势(C)", 1, 5, 3)
        iv = sc2.slider("投入(I)", 1, 5, 3)
        lv = sc3.slider("后果(L)", 1, 5, 3)
        dv = sc4.slider("难度(D)", 1, 5, 3)
        
        score = (cv*0.3 + iv*0.2 + lv*0.3 + dv*0.2) * 20
        if score >= 85: r_lv, r_ms, r_yr = "核心商密(一级)", "强加密+物理隔离", 10
        elif score >= 65: r_lv, r_ms, r_yr = "重要商密(二级)", "水印+访问控制", 5
        else: r_lv, r_ms, r_yr = "一般商密(三级)", "保密条款", 3
        
        st.info(f"评估得分: {score} | 建议级别: {r_lv} | 建议年限: {r_yr}年")
        
        f_lv = st.selectbox("确定密级", ["核心商密(一级)", "重要商密(二级)", "一般商密(三级)"], index=["核心商密(一级)", "重要商密(二级)", "一般商密(三级)"].index(r_lv))
        f_yr = st.number_input("确定年限", value=r_yr)
        f_ms = st.text_area("确定措施", value=r_ms)
        
        if st.form_submit_button("提交定密审批"):
            if s_name and curr_ts and curr_zt:
                new_s = {"秘点编号": curr_ts, "载体编号": curr_zt, "信息名称": s_name, "载体名称": c_name, "申请人": user['姓名'], "审批人": "待审", "密级": f_lv, "保密措施": f_ms, "保密起期": datetime.now().strftime("%Y-%m-%d"), "保密止期": (datetime.now() + timedelta(days=f_yr*365)).strftime("%Y-%m-%d"), "存证状态": "待存证", "审批状态": "待审批"}
                st.session_state.secret_db = pd.concat([st.session_state.secret_db, pd.DataFrame([new_s])], ignore_index=True)
                add_log(curr_ts, "定密申请", f"申请人:{user['姓名']}")
                st.success("申请已提交")
            else: st.error("请完善编号和名称")

# B. 定密审批
elif menu == "定密审批中心":
    st.header("⚖️ 定密申请审批")
    pending = st.session_state.secret_db[st.session_state.secret_db["审批状态"] == "待审批"]
    if pending.empty: st.info("无待处理申请")
    else:
        for idx, row in pending.iterrows():
            with st.expander(f"待审: {row['信息名称']} ({row['秘点编号']})"):
                u_lv = st.selectbox("审定密级", ["核心商密(一级)", "重要商密(二级)", "一般商密(三级)"], index=["核心商密(一级)", "重要商密(二级)", "一般商密(三级)"].index(row['密级']), key=f"lv_{idx}")
                u_ms = st.text_area("审定措施", value=row['保密措施'], key=f"ms_{idx}")
                if st.button("批准通过", key=f"ok_{idx}"):
                    st.session_state.secret_db.at[idx, "审批状态"] = "已通过"
                    st.session_state.secret_db.at[idx, "审批人"] = user['姓名']
                    st.session_state.secret_db.at[idx, "密级"] = u_lv
                    st.session_state.secret_db.at[idx, "保密措施"] = u_ms
                    add_log(row['秘点编号'], "定密核准", f"审批人:{user['姓名']}")
                    st.rerun()

# C. 管理台账
elif menu == "数字化台账":
    st.header("📊 数字化管理台账")
    st.dataframe(st.session_state.secret_db, use_container_width=True)
    if st.button("标记选中项已存证"): st.toast("模拟存证成功")

# D. 借阅申请与审批
elif menu == "借阅申请与审批":
    st.header("📂 借阅流程管理")
    t1, t2 = st.tabs(["借阅申请", "借阅审批"])
    with t1:
        valid = st.session_state.secret_db[st.session_state.secret_db["审批状态"]=="已通过"]
        with st.form("loan_apply"):
            s_pick = st.selectbox("选择秘点", valid["信息名称"] if not valid.empty else ["无"])
            reason = st.text_input("借阅理由")
            if st.form_submit_button("提交借阅申请"):
                s_code = valid[valid["信息名称"] == s_pick]["秘点编号"].values[0]
                new_l = {"单号": f"LN-{datetime.now().strftime('%H%M%S')}", "秘点编号": s_code, "信息名称": s_pick, "借阅人": user['姓名'], "状态": "待审批", "申请时间": datetime.now().strftime("%Y-%m-%d"), "预计归还": (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d"), "实际归还": "-"}
                st.session_state.loan_db = pd.concat([st.session_state.loan_db, pd.DataFrame([new_l])], ignore_index=True)
                st.success("申请已提交")
    with t2:
        pending_loan = st.session_state.loan_db[st.session_state.loan_db["状态"] == "待审批"]
        for idx, row in pending_loan.iterrows():
            if st.button(f"核准借出: {row['信息名称']} ({row['借阅人']})", key=f"la_{idx}"):
                st.session_state.loan_db.at[idx, "状态"] = "已借出"
                add_log(row['秘点编号'], "借阅批准", f"借阅人:{row['借阅人']}")
                st.rerun()
        st.dataframe(st.session_state.loan_db)

# E. 归还确认管理 (新增检索)
elif menu == "归还确认管理":
    st.header("🔄 秘点归还确认")
    search_q = st.text_input("🔍 搜索借阅记录 (编号/秘点名/借阅人)")
    
    loans = st.session_state.loan_db
    if search_q:
        loans = loans[loans['秘点编号'].str.contains(search_q) | loans['信息名称'].str.contains(search_q) | loans['借阅人'].str.contains(search_q)]
    
    for idx, row in loans[loans["状态"] == "已借出"].iterrows():
        if st.button(f"确认归还确认: {row['信息名称']} (单号:{row['单号']})", key=f"ret_{idx}"):
            st.session_state.loan_db.at[idx, "状态"] = "已归还"
            st.session_state.loan_db.at[idx, "实际归还"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            add_log(row['秘点编号'], "归还核验", "载体已回库")
            st.rerun()
    st.dataframe(loans)

# F. 标识生成与溯源 (二维码优化)
elif menu == "标识生成与溯源":
    st.header("🖨️ 标识生成与二维码")
    approved = st.session_state.secret_db[st.session_state.secret_db["审批状态"]=="已通过"]
    if not approved.empty:
        sel = st.selectbox("选择秘点", approved["信息名称"])
        s_data = approved[approved["信息名称"]==sel].iloc[0]
        logs = st.session_state.flow_logs[st.session_state.flow_logs["秘点编号"] == s_data["秘点编号"]]
        
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"<div style='border:2px solid red;padding:10px'><h3>商业秘密</h3><p>编号: {s_data['秘点编号']}<p>载体: {s_data['载体编号']}<p>到期: {s_data['保密止期']}</div>", unsafe_allow_html=True)
        with c2:
            # 微信扫码核心优化：纯文本换行格式，去特殊字符
            qr_content = f"【商密标签】\n秘点编号:{s_data['秘点编号']}\n载体编号:{s_data['载体编号']}\n当前状态:{logs['环节'].iloc[-1] if not logs.empty else '在库'}\n更新时间:{datetime.now().strftime('%m-%d %H:%M')}"
            qr = qrcode.make(qr_content)
            buf = io.BytesIO()
            qr.save(buf, format="PNG")
            st.image(buf.getvalue(), caption="微信扫码核对信息")
            st.download_button("下载标识二维码", buf.getvalue(), f"QR_{s_data['秘点编号']}.png")

# G. 历史审计检索
elif menu == "历史审计检索":
    st.header("📜 历史流转审计")
    q = st.text_input("🔍 模糊检索编号或操作")
    logs = st.session_state.flow_logs
    if q: logs = logs[logs['秘点编号'].str.contains(q) | logs['环节'].str.contains(q)]
    st.dataframe(logs, use_container_width=True)