#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
衣镜-智能穿搭 - 执行任务接口（真实调用时使用）
调用方式:
    python scripts/execute_task.py --prompt "穿搭设计需求描述" --portrait-image "图片路径/URL/Base64" [--need-text] [--async]

功能:
    将用户的穿搭设计需求（prompt）、人物肖像基底图（portrait_image）与文字标签开关
    （need_text）异步提交至「衣镜-智能穿搭」工作流。工作流内部依次执行：
    内容安全审查 → 穿搭九宫格提示词组装 → 九宫格图像生成（1:1） → 状态轮询 → 3x3分割。
    提交成功后返回唯一 task_id，后续请使用 query_task.py 轮询查询任务结果。

仅使用 Python 标准库，无需安装第三方依赖。
appKey 获取：通过手机验证获取，详见 skill.md 前置准备。
"""

import argparse
import base64
import json
import os
import getpass
import urllib.request
import urllib.error
import urllib.parse

# 「衣镜-智能穿搭」工作流 flow_id
FLOW_ID = "6a39e1d03c51f2dc1a03d664"

# 工作流执行接口地址
EXECUTE_URL = f"https://route.showapi.com/flow/execute/{FLOW_ID}"


def get_app_key() -> str:
    """
    获取 AppKey 凭证

    优先从环境变量 SHOWAPI_APP_KEY 读取；未设置时交互式输入。
    appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备。

    Returns:
        str: 有效的 AppKey

    Raises:
        ValueError: AppKey 为空时抛出
    """
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    if not app_key.strip():
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")

    return app_key.strip()


def load_image_as_base64(image_input: str) -> str:
    """
    将图片输入统一清洗转换为 Base64 编码字符串（数据清洗）。

    支持三种输入形式：
    1. 本地图片文件路径：读取文件并转为 Base64
    2. 图片 URL（http/https）：下载图片后转为 Base64
    3. Base64 字符串：支持带 data:image/xxx;base64, 前缀（自动剥离前缀），
       或直接传入原始 Base64 字符串

    Args:
        image_input: 图片输入（路径 / URL / Base64）

    Returns:
        str: 纯 Base64 编码字符串

    Raises:
        ValueError: 输入为空时抛出
        Exception: 图片下载/读取失败时抛出
    """
    image_input = image_input.strip()
    if not image_input:
        raise ValueError("portrait_image 不能为空，请提供人物肖像基底图。")

    # 情况1：带 data URI 前缀的 Base64，剥离前缀
    if image_input.startswith("data:image"):
        return image_input.split(",", 1)[1]

    # 情况2：图片 URL，下载后转 Base64
    if image_input.lower().startswith(("http://", "https://")):
        try:
            req = urllib.request.Request(image_input, method="GET")
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
            return base64.b64encode(raw).decode("utf-8")
        except urllib.error.HTTPError as e:
            raise Exception(f"下载肖像图失败: HTTP {e.code}, {e.reason}")
        except Exception as e:
            raise Exception(f"下载肖像图失败: {str(e)}")

    # 情况3：本地文件路径，读取后转 Base64
    if os.path.isfile(image_input):
        with open(image_input, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    # 情况4：兜底，视为原始 Base64 字符串直接返回
    return image_input


def execute_task(
    prompt: str,
    portrait_image: str,
    need_text: bool = False,
    mode: str = "async"
) -> dict:
    """
    执行「衣镜-智能穿搭」九宫格生成任务（异步提交）

    Args:
        prompt: 穿搭设计需求描述（必填），涵盖穿搭风格、服装品类、拍摄场景、
                人物站姿、色彩搭配、面料质感、画面光影等
        portrait_image: 人物肖像基底图（必填），支持本地文件路径、图片URL或Base64字符串
        need_text: 九宫格每格是否添加穿搭风格文字标签，默认 False
        mode: 调用模式 async 或 sync，默认 async（强制异步）

    Returns:
        dict: 包含 showapi_res_body（含 task_id）、showapi_res_code 等字段的响应

    Raises:
        ValueError: 必填参数缺失时抛出
        Exception: 网络/接口/业务错误时抛出
    """
    # 1. 入参校验
    if not prompt or not prompt.strip():
        raise ValueError("prompt（穿搭设计需求描述）不能为空。")
    if not portrait_image or not str(portrait_image).strip():
        raise ValueError("portrait_image（人物肖像基底图）不能为空。")

    # 2. 获取凭证：优先环境变量，无则交互式输入
    app_key = get_app_key()

    # 3. 图片参数清洗：统一转换为 Base64 编码
    portrait_b64 = load_image_as_base64(str(portrait_image))

    # 4. 构建请求体（与工作流入参一一对应）
    payload = {
        "prompt": prompt.strip(),
        "portrait_image": portrait_b64,
        "need_text": bool(need_text)
    }

    # 5. 构建查询参数（包含 appKey）
    query_params = urllib.parse.urlencode({"appKey": app_key, "mode": mode})
    full_url = f"{EXECUTE_URL}?{query_params}"

    headers = {
        "Content-Type": "application/json"
    }

    # 6. 发起请求
    # 说明：async 模式提交后快速返回 task_id；sync 模式下工作流内部
    # 含图像生成轮询（最长600秒），因此超时设置需覆盖完整执行周期
    req = urllib.request.Request(
        full_url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=660) as response:
            if response.status >= 400:
                raise Exception(f"HTTP请求失败: {response.status}")

            data = json.loads(response.read().decode("utf-8"))

            # 7. 业务错误处理
            if data.get("showapi_res_code", -1) != 0:
                error_msg = data.get("showapi_res_error", "未知错误")
                raise Exception(f"API错误: {error_msg}")

            return data

    except urllib.error.HTTPError as e:
        raise Exception(f"HTTP请求失败: {e.code}, {e.reason}")
    except urllib.error.URLError as e:
        raise Exception(f"请求失败: {str(e.reason)}")
    except Exception as e:
        raise Exception(f"请求异常: {str(e)}")


def main():
    parser = argparse.ArgumentParser(description="衣镜-智能穿搭 - 异步提交九宫格生成任务")
    parser.add_argument(
        "--prompt", "-p", required=True,
        help="穿搭设计需求描述（穿搭风格/服装品类/拍摄场景/人物站姿/色彩搭配/面料质感/画面光影）"
    )
    parser.add_argument(
        "--portrait-image", "-i", required=True,
        help="人物肖像基底图，支持本地文件路径、图片URL或Base64字符串"
    )
    parser.add_argument(
        "--need-text", "-t", action="store_true",
        help="九宫格每格是否添加穿搭风格文字标签（默认不添加）"
    )
    parser.add_argument(
        "--async", dest="mode", action="store_const", const="async", default="async",
        help="使用异步模式（默认，提交后返回 task_id）"
    )
    parser.add_argument(
        "--sync", dest="mode", action="store_const", const="sync",
        help="使用同步模式（阻塞等待完整结果，耗时可达数分钟）"
    )

    args = parser.parse_args()

    result = execute_task(
        prompt=args.prompt,
        portrait_image=args.portrait_image,
        need_text=args.need_text,
        mode=args.mode
    )

    # 输出提交结果（含 task_id，用于后续 query_task.py 轮询）
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()