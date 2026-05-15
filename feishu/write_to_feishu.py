"""
将脚本 Markdown 文件自动写入飞书文档。

用法:
    python write_to_feishu.py --script <md文件路径> --title <文档标题>

依赖:
    pip install requests python-dotenv
"""

import argparse
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv


def load_env_files():
    current_dir = Path(__file__).resolve().parent
    candidate_paths = [
        current_dir.parent / ".env",
        current_dir.parent.parent / ".env",
    ]
    for env_path in candidate_paths:
        if env_path.exists():
            load_dotenv(env_path, override=False)


load_env_files()

APP_ID = os.getenv("FEISHU_APP_ID")
APP_SECRET = os.getenv("FEISHU_APP_SECRET")
FOLDER_TOKEN = os.getenv("FEISHU_FOLDER_TOKEN", "")
SESSION = requests.Session()
SESSION.trust_env = False

_token_cache = {"token": None, "expire_at": 0}


def get_token():
    if not APP_ID or not APP_SECRET:
        raise RuntimeError("未配置 FEISHU_APP_ID 或 FEISHU_APP_SECRET，请检查 .env。")
    if time.time() < _token_cache["expire_at"] - 600:
        return _token_cache["token"]
    resp = SESSION.post(
        "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
        json={"app_id": APP_ID, "app_secret": APP_SECRET},
    ).json()
    _token_cache["token"] = resp["tenant_access_token"]
    _token_cache["expire_at"] = time.time() + resp["expire"]
    return _token_cache["token"]


def create_document(title):
    body = {"title": title}
    if FOLDER_TOKEN:
        body["folder_token"] = FOLDER_TOKEN
    resp = SESSION.post(
        "https://open.feishu.cn/open-apis/docx/v1/documents",
        headers={"Authorization": f"Bearer {get_token()}"},
        json=body,
    ).json()
    if resp.get("code") != 0:
        raise RuntimeError(f"创建文档失败: {resp}")
    doc = resp["data"]["document"]
    return doc["document_id"], doc["revision_id"]


def insert_blocks(document_id, lines):
    """将文本行逐段插入文档，串行执行避免 index 冲突。"""
    parent_block_id = document_id
    index = 0
    for line in lines:
        line = line.strip()
        if not line:
            continue
        block_type = "heading1" if line.startswith("# ") else \
                     "heading2" if line.startswith("## ") else \
                     "heading3" if line.startswith("### ") else "text"
        content = line.lstrip("#").strip()
        block_type_id = 2 if block_type == "text" else 3 if block_type == "heading1" else 4 if block_type == "heading2" else 5
        block_body = {"block_type": block_type_id}
        elements = [{"text_run": {"content": content}}]
        if block_type == "text":
            block_body["text"] = {"elements": elements}
        elif block_type == "heading1":
            block_body["heading1"] = {"elements": elements}
        elif block_type == "heading2":
            block_body["heading2"] = {"elements": elements}
        else:
            block_body["heading3"] = {"elements": elements}

        payload = {
            "children": [block_body],
            "index": index,
        }
        response = SESSION.post(
            f"https://open.feishu.cn/open-apis/docx/v1/documents/{document_id}/blocks/{parent_block_id}/children",
            headers={"Authorization": f"Bearer {get_token()}"},
            json=payload,
            timeout=60,
        )
        try:
            resp = response.json()
        except requests.exceptions.JSONDecodeError as exc:
            raise RuntimeError(
                f"插入块失败，接口未返回 JSON。status={response.status_code}, body={response.text[:500]}"
            ) from exc
        if resp.get("code") != 0:
            print(f"  警告: 插入第{index}块失败: {resp}")
        index += 1
        time.sleep(0.4)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--script", required=True)
    parser.add_argument("--title", default="MCN脚本")
    args = parser.parse_args()

    with open(args.script, encoding="utf-8") as f:
        lines = f.readlines()

    print(f"创建飞书文档: {args.title}")
    doc_id, _ = create_document(args.title)
    print(f"文档 ID: {doc_id}")

    print("写入内容...")
    insert_blocks(doc_id, lines)

    url = f"https://docs.feishu.cn/docx/{doc_id}"
    print(f"完成: {url}")

    out_path = os.path.join(os.path.dirname(args.script), "feishu_url.txt")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(url)


if __name__ == "__main__":
    main()
