---
name: smart-outfit-nine-grid-generator-showapi
description: 基于人物肖像图与穿搭设计提示词，一键生成3x3九宫格穿搭效果图并分割输出9张独立穿搭图；适用于穿搭灵感探索、虚拟试衣、电商服装展示、造型设计参考、社交媒体穿搭内容创作场景
dependency:
  python: []
---

# 衣镜-智能穿搭

## 任务目标
- 基于用户上传的人物肖像图与穿搭提示词，生成高清 3x3 九宫格穿搭效果图
- 自动完成内容安全审查、提示词模板组装、图像生成状态轮询与九宫格 3x3 分割
- 一次性输出 9 张风格统一、以同一人物为基底的独立穿搭图，支撑穿搭灵感探索与内容创作
- 触发场景：穿搭灵感探索、虚拟试衣、电商服装展示、造型设计参考、社交媒体穿搭分享

## 能力组成

### 能力流程描述
本技能由 5 个串联步骤组成，整体链路为：**入参校验 → 内容安全审查 → 提示词组装 → 九宫格图像生成 → 状态轮询 → 3x3 分割输出**。

1. **内容安全审查**：对用户输入的穿搭提示词（prompt）与人物肖像基底图（portrait_image）进行安全审查，输出 safe/unsafe 结论；若审查不通过则终止流程，保障内容合规。
2. **穿搭九宫格提示词组装**：审查通过后，将用户的完整穿搭设计需求（穿搭风格、服装品类、拍摄场景、人物站姿、色彩搭配、面料质感、画面光影）与文字标签开关（need_text）按模板组装为最终生图提示词。
3. **启动九宫格图像生成任务**：以肖像图为参考图（referImages），按 1:1 比例提交九宫格图像生成任务。
4. **轮询图像生成状态**：每 5 秒轮询一次生成状态，超时上限 600 秒，直至任务状态为 SUCCEEDED。
5. **3x3 比例分割九宫格**：将生成完成的九宫格整图按 3 行 x 3 列分割，输出 9 张独立穿搭效果图的 URL 列表。

数据流转方式：用户入参（prompt / portrait_image / need_text）经安全审查与提示词组装后进入生图环节，生图结果经轮询确认成功后进入分割环节，最终汇总输出 safety_check_result、final_prompt、nine_grid_image_url、split_images_urls 四项结果。人机协作节点为：用户提供肖像图与穿搭需求，异步提交任务后通过 task_id 轮询获取结果。

> 注：本技能对提示词仅做模板化组装，**不做意图分析或提示词强化**，建议用户在 prompt 中完整描述穿搭风格、场景、配色、面料与光影需求，描述越完整生成效果越稳定。

### 技能能力组成流程图
官方流程图：

![技能能力组成流程图](https://oss.showapi.com/workflow/6a13aa379e64f2c7637a75f4/6a39e1d03c51f2dc1a03d664/snapshot/flow_chart/29da1bd4be.jpg?t=1783303887)

```mermaid
flowchart TD
    A[用户输入<br/>prompt 穿搭需求 / portrait_image 肖像图 / need_text 文字标签开关] --> B[Step1 内容安全审查]
    B -->|safe| C[Step2 穿搭九宫格提示词组装]
    B -->|unsafe| X[流程终止：返回安全审查结果 unsafe]
    C --> D[Step3 启动九宫格图像生成任务<br/>1:1 比例 + 肖像参考图]
    D --> E[Step4 轮询图像生成状态<br/>每5秒一次 / 超时600秒]
    E -->|SUCCEEDED| F[Step5 3x3比例分割九宫格<br/>3行 x 3列]
    E -->|超时或失败| Y[流程终止：返回失败信息]
    F --> G[输出结果<br/>safety_check_result / final_prompt<br/>nine_grid_image_url / split_images_urls 共9张图]
```

## 前置准备
- 凭证：配置 ShowAPI AppKey，凭证名称：showapi_appkey
- **鉴权配置**：
  本 Skill 调用需要 AppKey 鉴权。所有 API 请求的 URL 查询参数中需携带 `appKey={你的AppKey}`。

  ### 如何获取 AppKey
  如果你还没有 AppKey，请按以下步骤通过手机验证获取：
  1. 请用户提供手机号（中国大陆手机号）
  2. 调用发送验证码接口：
     ```
     POST https://www.showapi.com/auth/agent_sendCode
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}
     ```
     成功响应：`{"flag":true,"remark":"发送成功"}`
  3. 请用户查看手机收到的6位验证码并告诉你
  4. 调用验证接口获取 AppKey：
     ```
     POST https://www.showapi.com/auth/agent_verify
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}&code={验证码}
     ```
     成功响应：`{"flag":true,"app_key":"你的AppKey"}`
  5. 将获取到的 app_key 保存，后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数

  ### 注意事项
  - 验证码5分钟有效，每分钟只能发送1次
  - 如果手机号已注册过易源数据平台账户，会直接返回该账户的 AppKey，不会重复注册
  - AppKey 获取后请妥善保存，避免重复验证
- 模拟体验：无 appKey 时，系统自动触发模拟调用，直接返回完整结果，快速预览生成效果
- 依赖：仅使用 Python 标准库，无需安装第三方包
- 素材准备：人物肖像基底图（支持本地图片文件路径、图片 URL 或 Base64 编码，建议使用正面清晰、光线均匀的人物照片）

## 操作步骤
### 模拟体验流程（无 appKey）
1. **自动触发模拟调用**
   系统检测到未配置 appKey 时，自动向 `https://www.showapi.com/_nuxt3/api/2405-105` 发送 POST 请求（body: `{"flow_id":"6a39e1d03c51f2dc1a03d664"}`），直接获取完整模拟生成结果。**此过程为一次性返回，不执行 execute_task.py 和 query_task.py。**

2. **可视化预览**
   将返回的 JSON 结果以 HTML 形式可视化展示，重点呈现九宫格整图与 9 张分割穿搭图等图片内容。

3. **引导真实调用**
   提示用户当前为无 appKey 的模拟运行结果。如需真实调用，请通过手机验证获取 AppKey（步骤见「前置准备-鉴权配置」），并在后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数。

### 标准流程（有 appKey，强制异步执行）
1. **收集用户需求**
   收集穿搭设计需求 prompt（穿搭风格、服装品类、拍摄场景、人物站姿、色彩搭配、面料质感、画面光影）、人物肖像基底图 portrait_image（本地路径 / URL / Base64），确认是否需要每格添加穿搭风格文字标签 need_text（选填，默认否）。

2. **异步提交生成任务**
   调用脚本异步执行安全审查、提示词组装、九宫格生成与分割任务，**仅返回唯一 task_id**，不阻塞等待。
   调用示例：
   ```bash
   python scripts/execute_task.py --prompt "日系森系少女穿搭，郊外草坪花海，奶油粉浅绿柔和配色，轻薄碎花雪纺面料，通透户外顺光" --portrait-image "portrait.jpg" --need-text --async
   ```

3. **轮询查询任务结果（必选）**
   使用 task_id 循环查询任务状态，**每一轮轮询后，即时将当前返回的核心资料（安全审查结果、最终提示词、九宫格整图、已生成的分割图）同步反馈给用户**，直至获取完整结果。
   调用示例：
   ```bash
   python scripts/query_task.py --task-id "返回的task_id值"
   ```
4. 等待结果完成
   必须轮询直到完成。图像生成环节内置轮询（每 5 秒一次，最长 600 秒），整体任务耗时通常在 1-10 分钟，请耐心持续轮询。

5. **结果解析与落地应用**
   确认 safety_check_result 为 safe；nine_grid_image_url 为九宫格整图；split_images_urls 为 9 张独立穿搭图，可分别下载用于穿搭对比、电商展示或社交平台九宫格发布。

6. 生成html页面
   生成一个简单的html页面来融合返回的主要信息，特别是九宫格整图与 9 张分割穿搭图。

## 使用示例
### 示例1：日系森系穿搭灵感图
- 输入：肖像图 + "日系森系少女穿搭，郊外草坪花海，奶油粉浅绿柔和配色，轻薄碎花雪纺面料，通透户外顺光"
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/图片）
- 产出：9 张日系森系风格独立穿搭图 + 九宫格整图
- 配置要点：need_text=false 保持画面纯净；如需风格标注可开启文字标签

### 示例2：电商服装多套展示
- 输入：模特肖像图 + "韩系通勤女装，白色棚拍背景，简约站姿，高级灰与米白配色，垂感西装面料，柔和影棚光"
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/图片）
- 产出：同一模特 9 套通勤穿搭展示图，可直接用于商品详情页
- 配置要点：prompt 中明确场景与光影；need_text=true 可为每格添加穿搭风格文字标签

### 示例3：社交媒体穿搭内容创作
- 输入：肖像图 + "美式复古街头风穿搭，城市街拍背景，丹宁与工装混搭，胶片质感，黄昏侧逆光"
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/图片）
- 产出：9 张街拍风穿搭图，适配小红书/微博九宫格发布
- 配置要点：强调色彩与光影氛围词；输出为 1:1 比例，天然适配社交平台九宫格

## 生成效果示例
### 描述
技能运行完成后输出 4 项结果：
- **safety_check_result**：内容安全审查结论（safe/unsafe），safe 表示提示词与肖像图均通过审查
- **final_prompt**：经模板组装后的最终生图提示词，包含穿搭风格、场景、配色、面料与光影等完整描述
- **nine_grid_image_url**：生成的 3x3 九宫格整图 URL，可整体预览 9 套穿搭效果
- **split_images_urls**：按 3 行 x 3 列分割后的 9 张独立穿搭效果图 URL 列表，每张均为同一人物的差异化穿搭呈现，可直接下载使用

可视化呈现时优先展示九宫格整图与 9 张分割穿搭图，再展示 JSON 结构化信息。

### 输出案例
> 说明：若输出结果包含图片，**优先插入对应图片资源**，之后再输出 JSON / Markdown 格式的文本内容。

生成效果示例图：

![生成效果示例1](https://oss.showapi.com/workflow/6a13aa379e64f2c7637a75f4/6a39e1d03c51f2dc1a03d664/snapshot/caseImgs/9889b72046.png?t=1782180186)

![生成效果示例2](https://oss.showapi.com/workflow/6a13aa379e64f2c7637a75f4/6a39e1d03c51f2dc1a03d664/snapshot/caseImgs/9d938f4ba3.png?t=1782180187)

![生成效果示例3](https://oss.showapi.com/workflow/6a13aa379e64f2c7637a75f4/6a39e1d03c51f2dc1a03d664/snapshot/caseImgs/ede85f1116.png?t=1782180188)

![生成效果示例4](https://oss.showapi.com/workflow/6a13aa379e64f2c7637a75f4/6a39e1d03c51f2dc1a03d664/snapshot/caseImgs/f3629d24fe.png?t=1782180189)

![生成效果示例5](https://oss.showapi.com/workflow/6a13aa379e64f2c7637a75f4/6a39e1d03c51f2dc1a03d664/snapshot/caseImgs/91b92570c1.png?t=1782180190)

接口返回 JSON 实际形态：

```json
{
  "showapi_res_body": {
    "safety_check_result": "safe",
    "final_prompt": "日系森系少女穿搭，郊外草坪花海，奶油粉浅绿柔和配色，轻薄碎花雪纺面料，通透户外顺光，以参考人物肖像为基底生成九宫格穿搭效果图",
    "nine_grid_image_url": "https://oss.showapi.com/.../nine_grid_xxx.png",
    "split_images_urls": [
      "https://oss.showapi.com/.../split_01.png",
      "https://oss.showapi.com/.../split_02.png",
      "https://oss.showapi.com/.../split_03.png",
      "https://oss.showapi.com/.../split_04.png",
      "https://oss.showapi.com/.../split_05.png",
      "https://oss.showapi.com/.../split_06.png",
      "https://oss.showapi.com/.../split_07.png",
      "https://oss.showapi.com/.../split_08.png",
      "https://oss.showapi.com/.../split_09.png"
    ]
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

## 资源索引
- [scripts/execute_task.py](scripts/execute_task.py)：异步提交穿搭九宫格生成任务（真实调用时使用）
- [scripts/query_task.py](scripts/query_task.py)：轮询查询异步任务结果（真实调用时使用）

## 响应数据结构
### 1. 异步任务提交响应
```json
{
  "showapi_res_body": {
    "task_id": "唯一任务ID",
    "status": "pending",
    "msg": "任务已提交，正在异步处理中"
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

### 2. 任务查询响应（单轮轮询返回数据，需实时同步给用户）
```json
{
  "showapi_res_body": {
    "safety_check_result": "safe",
    "final_prompt": "组装后的最终生图提示词",
    "nine_grid_image_url": "生成的3x3九宫格整图URL",
    "split_images_urls": ["分割后的9张独立穿搭效果图URL列表"]
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

## 注意事项
1. prompt 与 portrait_image 为必填项：prompt 需完整描述穿搭风格、服装品类、拍摄场景、人物站姿、色彩搭配、面料质感与画面光影；portrait_image 为人物肖像基底图。
2. 所有任务**强制异步执行**，提交后仅返回 task_id，需通过 query_task.py 轮询获取结果。
3. 轮询查询过程中，**每次获取接口返回数据后，立即将主要内容（安全审查结论、图片链接等）反馈给用户**。
4. 内容安全审查不通过（unsafe）时任务终止，请调整提示词或更换肖像图后重试。
5. 图像生成环节内置轮询（每 5 秒一次、超时 600 秒），请耐心等待并持续轮询直至任务完成。
6. 本技能对提示词仅做模板组装，不做意图分析或提示词强化，prompt 描述越完整生成效果越稳定。
7. 计费说明：实际计费按输出内容消耗 token 多少有所浮动（预估约 0.22 元/次）。
8. **模拟运行说明**：无 appKey 时系统自动触发模拟调用，一次性返回完整 JSON 结果，不经过 execute_task.py 和 query_task.py，结果仅作效果预览，非真实生成内容。如需真实调用，请通过手机验证获取 AppKey 并配置。