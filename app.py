import streamlit as st
from knowledge_base import get_knowledge_service
from file_uploader import render_main_interface
import config_data as config
from rag import RagService

# 1. 页面基础配置
st.set_page_config(
    page_title="考公学习知识问答小助手",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 2. 全局 CSS 样式注入
st.markdown("""
<style>
    /* 全局背景 */
    .main {
        background-color: #f0f2f6;
    }
    /* 标题区域 */
    .header-container {
        text-align: center;
        padding: 2rem 0;
        margin-bottom: 2rem;
        background: white;
        border-radius: 15px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
    }
    .main-title {
        font-size: 2.5rem;
        color: #1e3a8a;
        font-weight: 800;
        letter-spacing: -1px;
    }
    /* 修复后的文件信息展示样式 */
    .info-grid {
        display: grid;
        grid-template-columns: 1fr 1fr 1fr;
        gap: 20px;
        margin-bottom: 20px;
        padding: 15px;
        background: #f8fafc;
        border-radius: 10px;
        border: 1px solid #e2e8f0;
    }
    .info-item h4 {
        margin: 0;
        font-size: 0.85rem;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .info-item p {
        margin: 5px 0 0 0;
        font-size: 1rem;
        color: #0f172a;
        font-weight: 600;
        word-break: break-all; /* 强制长文件名换行 */
    }
    /* 自定义错误提示样式 */
    .custom-error {
        background-color: #fee2e2;
        border-left: 5px solid #ef4444;
        color: #991b1b;
        padding: 15px;
        border-radius: 5px;
        margin: 20px 0;
        font-weight: 500;
        animation: fadeIn 0.5s;
    }
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(-10px); }
        to { opacity: 1; transform: translateY(0); }
    }
</style>
""", unsafe_allow_html=True)

# 3. 初始化全局服务
def init_service():
    if "service" not in st.session_state:
        with st.spinner("正在加载向量数据库服务..."):
            st.session_state["service"] = get_knowledge_service()

def main():
    init_service()

    # 页面头部
    st.markdown("""
    <div class="header-container">
        <div class="main-title">⚖️ 您的专属考公知识库</div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()
    if "message" not in st.session_state:
        st.session_state["message"] = [{"role": "assistant", "content": "您好，您有什么问题想向我了解的吗？"}]

    if "rag" not in st.session_state:
        st.session_state["rag"] = RagService()

    # 检查 session_id 是否已存在，如果不存在则创建一个
    if "session_id" not in st.session_state:
        # 为当前用户会话生成一个唯一的 ID
        import uuid
        st.session_state["session_id"] = str(uuid.uuid4())

    # 历史信息渲染
    for message in st.session_state["message"]:
        st.chat_message(message["role"]).write(message["content"])

    prompt = st.chat_input()

    if prompt:
        st.chat_message("user").write(prompt)
        st.session_state["message"].append({"role": "user", "content": prompt})

        ai_res_list = []

        with st.spinner("AICustomerService is thinking..."):
            res_stream = st.session_state["rag"].chain.stream({"input":prompt}, config={"session_id": st.session_state["session_id"]})

            def capture(generator, cache_list):
                for chunk in generator:
                    cache_list.append(chunk)
                    yield chunk

            st.chat_message("assistant").write_stream(capture(res_stream, ai_res_list))
            st.session_state["message"].append({"role": "assistant", "content": "".join(ai_res_list)})

    # 导入并运行侧边栏和主界面逻辑
    render_main_interface()


if __name__ == "__main__":
    main()