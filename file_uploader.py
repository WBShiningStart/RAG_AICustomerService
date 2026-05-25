import chardet
import streamlit as st
from streamlit_pdf_viewer import pdf_viewer
import pandas as pd

def render_main_interface():
    # 获取服务，增加防御性判断
    service = st.session_state.get("service")
    if not service:
        st.error("⚠️ 系统服务未初始化，请刷新页面重试。")
        return

    # 侧边栏
    with st.sidebar:
        st.header("📂 知识库管理")
        uploader_file = st.file_uploader(
            "点击或拖拽文件至此",
            type=['pdf', 'txt', 'csv'],
            accept_multiple_files=False,
            label_visibility="collapsed"
        )

        st.divider()
        st.info("💡 **支持格式**：\n- PDF (含双栏/扫描件)\n- TXT\n- CSV")

    # 主界面逻辑
    if uploader_file is not None:
        # 文件元数据展示 (修复显示不全问题)
        file_name = uploader_file.name
        file_type = uploader_file.type
        file_size = uploader_file.size / 1024

        raw_data = uploader_file.read(10000)
        decoded = chardet.detect(raw_data)
        file_encoding = decoded['encoding']

        uploader_file.seek(0)

        print(f"检测到文件编码为: {file_encoding}")

        st.markdown(f"""
        <div class="info-grid">
            <div class="info-item">
                <h4>📄 文件名</h4>
                <p>{file_name}</p>
            </div>
            <div class="info-item">
                <h4>📝 格式</h4>
                <p>{file_type.upper().replace('APPLICATION/', '')}</p>
            </div>
            <div class="info-item">
                <h4>💾 大小</h4>
                <p>{file_size:.2f} KB</p>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")
        st.subheader(f"🔍 内容预览与处理")

        # 使用容器包裹，让错误提示位置更固定
        with st.container(border=True):
            file_extension = file_name.split('.')[-1].lower()

            try:
                # 1. 预览逻辑
                if file_extension == "pdf":
                    uploader_file.seek(0)
                    binary_data = uploader_file.read()
                    pdf_viewer(input=binary_data, width='100%', height=500)

                elif file_extension == "csv":
                    # 自动处理编码读取预览
                    try:
                        df = pd.read_csv(uploader_file, encoding=file_encoding)
                    except Exception as e:
                        st.error(f"依然解析失败，请检查文件格式: {e}")
                    st.dataframe(df, use_container_width=True, height=400)

                elif file_extension == "txt":
                    uploader_file.seek(0)
                    text = uploader_file.getvalue().decode(file_encoding, errors="replace")
                    st.code(text, language="text")

                # 2. 处理与上传逻辑 (关键修复：确保 service 存在)
                with st.spinner("🚀 正在解析文档并写入向量库..."):
                    # 注意：这里需要重置指针，因为上面的预览可能已经读到了文件末尾
                    uploader_file.seek(0)
                    result = service.process_and_upload(uploader_file, file_name)

                    if "[成功]" in result:
                        st.toast("🎉 处理完成,内容已成功载入向量库！")
                    else:
                        st.toast(result)

            except Exception as e:
                # 修复报错位置：在显眼位置显示自定义样式的错误
                st.markdown(f"""
                <div class="custom-error">
                    <h4>⚠️ 处理失败</h4>
                    <p>错误详情：{str(e)}</p>
                </div>
                """, unsafe_allow_html=True)

    else:
        # 空状态提示
        st.markdown("""
        <div style="text-align: center; color: #94a3b8; margin-top: 50px;">
            <h3>👈 请在左侧侧边栏上传文档</h3>
            <p>系统将自动为您搭建专属知识库</p>
        </div>
        """, unsafe_allow_html=True)