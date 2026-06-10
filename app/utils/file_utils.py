import os
import zipfile
import shutil


def save_uploaded_file(file, upload_dir, target_name=None):
    os.makedirs(upload_dir, exist_ok=True)
    name = target_name if target_name else file.filename
    path = os.path.join(upload_dir, name)
    file.save(path)
    return path


def unzip_and_find_yaml(zip_path, extract_dir):
    """解压 zip 并返回 yaml 路径"""

    _safe_extract(zip_path, extract_dir)
    _flatten_dir(extract_dir)

    yaml_path = _find_yaml(extract_dir)

    return yaml_path


# ================= 内部工具 =================

def _safe_extract(zip_path, extract_dir):
    os.makedirs(extract_dir, exist_ok=True)

    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        base_dir = os.path.realpath(extract_dir)

        for member in zip_ref.namelist():
            member_path = os.path.realpath(os.path.join(extract_dir, member))

            if not member_path.startswith(base_dir):
                raise Exception("非法压缩路径（Zip Slip）")

        zip_ref.extractall(extract_dir)


def _flatten_dir(extract_dir):
    """如果只有一层目录，展开"""
    items = os.listdir(extract_dir)

    if len(items) == 1:
        inner_path = os.path.join(extract_dir, items[0])

        if os.path.isdir(inner_path):
            for item in os.listdir(inner_path):
                shutil.move(
                    os.path.join(inner_path, item),
                    os.path.join(extract_dir, item)
                )
            os.rmdir(inner_path)


def _find_yaml(root_dir):
    """优先找 data.yaml，否则找任意 yaml"""

    # 优先 data.yaml
    for root, _, files in os.walk(root_dir):
        for f in files:
            if f == "data.yaml":
                return os.path.join(root, f)

    # fallback
    for root, _, files in os.walk(root_dir):
        for f in files:
            if f.endswith(".yaml"):
                return os.path.join(root, f)

    return None