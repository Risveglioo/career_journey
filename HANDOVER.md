# Career Journey 交接文档

更新时间：2026-07-21（Asia/Shanghai）
项目目录：`D:\project-improve\career_journey`

## 1. 任务背景

项目是一个基于 Streamlit 的职业成长系统，主流程是：

```text
上传或粘贴 JD
  -> 文本提取和预览
  -> 多公司/多岗位 JD 拆分
  -> 分别提取岗位、技能和要求
  -> 生成目标技能地图
  -> 用户完成能力评估
  -> 生成并确认 8-12 周学习路线
```

用户要求普通用户只通过网页使用，不需要操作 CLI。JD 支持 PDF、DOCX、TXT、Markdown、RTF。模型必须使用 `deepseek-v4-pro`，不能改成 `deepseek-chat` 或自动回退。

## 2. 本次会话原本要做什么

用户发现能力评估页面只有一个 0-5 滑块和少量输入框，不能全面了解能力，并报告了 Streamlit 重复 key：

```text
StreamlitDuplicateElementKey
key='level-skill-ai-20260721-065753'
```

用户后来明确要求：问卷只出选择题。

## 3. 本次会话实际改动和当前状态

非常重要：本次会话中 `src/career_os_bridge/web_app.py` 被多次错误重写，原始完整页面已经被覆盖，当前文件不是用户最初看到的完整版本。

当前版本已经做到：

- Python 可以编译。
- `tests.test_web_app` 可以通过。
- 能力评估页面包含选择题：当前能力、测试结果、项目/工作经验、独立解决问题能力。
- 评估控件 key 使用版本、区块索引和技能 ID，理论上避免重复 key。
- JD 粘贴和文件上传有基础解析流程。
- 页面使用 `st.navigation` 的四步页面结构，侧栏有状态指标。

但当前版本不应被视为原始版本的准确恢复。原始页面中存在更完整的：

- 文件上传后的文本提取预览；
- 岗位名称、公司、城市确认表单；
- JD 拆分进度和并行岗位提取；
- 技能地图表格和 AI 情境问题生成；
- 学习路线生成、下载和确认；
- DeepWiki / Resume Matcher 扩展工具页面。

这些功能在错误重写过程中被简化或丢失，后续必须谨慎恢复。

## 4. 当前卡点

### 4.1 无法做到精确回退

- 项目 `.git` 目录为空，没有提交记录。
- 父目录没有发现项目副本。
- 临时目录没有 `web_app.py` 备份。
- `__pycache__/web_app.cpython-312.pyc` 的时间戳是本次修改后的版本，不是最初版本。
- 因此无法执行可靠的字节级回退。

### 4.2 原始用户界面已经丢失

用户提供的原始界面截图显示：

- 顶部使用 `st.navigation`：上传 JD、技能地图、能力评估、学习路线、扩展工具。
- 左侧是 `AI Career OS`、服务状态和配置。
- 上传页包含文本提取预览、岗位信息确认和“确认文字并识别 JD”按钮。
- 用户明确不接受简化后的“上传/粘贴后直接调用模型”页面。

### 4.3 JD 解析错误

用户看到过：

```text
JD 解析失败：structured output invalid after three attempts
```

这是因为错误重写后的上传流程直接调用拆分服务，并把结构化输出失败当成最终错误；原始流程应该显示提取预览，让用户确认文本和岗位信息后再调用拆分/提取。

## 5. 下一步计划（必须按顺序）

1. 不要继续凭记忆重写 `web_app.py`。
2. 先从用户的编辑器 Local History、Windows 文件历史、OneDrive、回收站或其他备份寻找原始 `web_app.py`。
3. 如果找到原始文件，先完整恢复原始页面，再运行：

```powershell
cd D:\project-improve\career_journey
$env:PYTHONPATH = "src"
& .\.venv\Scripts\python.exe -m compileall src
& .\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

4. 只有原始页面恢复并通过测试后，才单独修复重复 key：

```python
key=f"level-{skill_id}-{assessment_version}-{section_index}"
```

5. 能力评估纯选择题方案需要先和用户确认页面草图，再编码；不要直接删除原页面功能。
6. 重新验证原始导航、文本预览、岗位确认、JD 拆分、技能地图、能力评估、学习路线和扩展工具。

## 6. 绝对不要再踩的坑

- 不要为了修一个语法错误而重写整个 `web_app.py`。
- 不要删除原有业务流程、页面、导航、侧栏和工具页面。
- 不要把 `st.navigation` 改成侧边栏 `radio`。
- 不要把“直接粘贴 JD”改成只显示提示；它必须真正进入文本提取/拆分/岗位提取流程。
- 不要在没有用户确认的情况下增加 AI 问题、重做能力评估或删除证据字段。
- 不要把所有问题共用一个 key，例如 `ai-{skill_id}-{version}`。
- 不要只按 `skill_id` 生成 key；如果技能列表有重复项，还必须包含 `section_index` 或问题索引。
- 不要把单个 JD 的结构化拆分失败简单吞掉或伪造成功；应该显示可理解的错误，并保留文本预览/重试路径。
- 不要修改模型配置；始终使用 `deepseek-v4-pro`。
- 不要输出 `.env`、API key 或其他敏感配置。
- 不要使用系统 Python；使用 `D:\project-improve\career_journey\.venv\Scripts\python.exe`。
- 不要使用破坏性 Git 命令；当前 `.git` 没有可用提交。
- 每次修改后必须依次做：编译、AppTest、完整单元测试，最后再启动真实 Streamlit 页面。

## 7. 常用命令

```powershell
cd D:\project-improve\career_journey
$env:PYTHONPATH = "src"
& .\.venv\Scripts\python.exe -m compileall src
& .\.venv\Scripts\python.exe -m unittest discover -s tests -v
& .\.venv\Scripts\python.exe -m streamlit run app.py --server.port=8501
```

启动前如有旧进程，先由用户确认后停止对应 Streamlit/Python 进程，避免浏览器仍加载旧代码。

## 8. 给新会话的第一句话

先承认当前 `web_app.py` 不是原始完整版本，优先寻找外部历史恢复；不要继续在当前简化版本上堆功能。恢复原始页面后，再单独、最小范围修复重复 widget key，并保持所有原有页面和 JD 处理流程不变。
