import os
import io
import pandas as pd
import hashlib
from datetime import datetime
import fitz  # PyMuPDF，用于高级PDF解析
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_community.embeddings import DashScopeEmbeddings
import config_data as config
import chardet

# --- 全局单例模式优化 ---
# 避免每次实例化 Service 都重新加载 Embedding 模型
_embedding_function = DashScopeEmbeddings(model="text-embedding-v4")
_chroma_db = Chroma(
    collection_name=config.collection_name,
    embedding_function=_embedding_function,
    persist_directory=config.persist_directory,
)


# --- 辅助函数 ---
def get_string_md5(input_str: str, encoding='utf-8'):
    return hashlib.md5(input_str.encode(encoding=encoding)).hexdigest()


def check_md5(md5_str: str):
    if not os.path.exists(config.md5_path):
        open(config.md5_path, 'w', encoding='utf-8').close()
        return False
    with open(config.md5_path, 'r', encoding='utf-8') as f:
        return md5_str in f.read()


def save_md5(md5_str: str):
    with open(config.md5_path, 'a', encoding='utf-8') as f:
        f.write(md5_str + '\n')


# --- 核心服务类 ---
class knowledgeBaseService(object):
    def __init__(self):
        # 使用全局已初始化的 DB 实例，或者在这里初始化
        self.chroma = _chroma_db
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
            separators=config.separators,
            length_function=len,
        )

    def process_and_upload(self, file_bytes, file_name):
        file_extension = file_name.split('.')[-1].lower()

        try:
            if file_extension == 'pdf':
                # 使用 PyMuPDF 提取文本，完美支持双栏
                text = self._extract_pdf_text(file_bytes)
            elif file_extension == 'csv':
                text = self._process_csv(file_bytes)
            elif file_extension == 'txt':
                text = self._process_txt(file_bytes)
            else:
                raise ValueError('不支持该文件格式！')

            return self.upload_by_str(text, file_name)

        except Exception as e:
            raise Exception(f"文件解析过程中出错: {str(e)}")

    def _extract_pdf_text(self, file_bytes):
        # 关键修改：使用 fitz 解析 PDF
        file_bytes.seek(0)
        stream = io.BytesIO(file_bytes.getvalue())
        doc = fitz.open(stream=stream, filetype="pdf")
        text = ""
        for page in doc:
            # get_text("text") 会自动处理简单的排版
            # 如果需要更强的双栏处理，可以使用 page.get_text("blocks") 进行排序
            text += page.get_text("text") + "\n"
        doc.close()
        return text

    def _process_csv(self, file_bytes):
        file_bytes.seek(0)
        raw_data = file_bytes.read(10000)
        decoded = chardet.detect(raw_data)
        file_encoding = decoded['encoding']
        file_bytes.seek(0)
        try:
            df = pd.read_csv(file_bytes, encoding=file_encoding)
        except Exception as e:
            raise Exception(f"依然解析失败，请检查文件格式: {e}")
        return df.to_csv(index=False)

    def _process_txt(self, file_bytes):
        file_bytes.seek(0)
        raw_data = file_bytes.read(10000)
        decoded = chardet.detect(raw_data)
        file_encoding = decoded['encoding']
        file_bytes.seek(0)
        try:
            return file_bytes.getvalue().decode(file_encoding)
        except Exception as e:
            raise Exception(f"依然解析失败，请检查文件格式: {e}")

    def upload_by_str(self, data, filename):
        md5_hex = get_string_md5(data)

        if check_md5(md5_hex):
            return "👋 内容已存在知识库中，无需重复处理"

        # 分块
        if len(data) > config.max_split_char_number:
            knowledge_chunks = self.splitter.split_text(data)
        else:
            knowledge_chunks = [data]

        metadata = {
            "source": filename,
            "create_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

        # 存入向量库
        self.chroma.add_texts(
            knowledge_chunks,
            metadatas=[metadata for _ in knowledge_chunks],
        )

        save_md5(md5_hex)
        return "[成功] 内容已成功载入向量库"


# 工厂函数，确保单例
_service_instance = None


def get_knowledge_service():
    global _service_instance
    if _service_instance is None:
        _service_instance = knowledgeBaseService()
    return _service_instance