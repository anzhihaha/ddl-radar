# L7 评测报告

本次评测两项：**Context7 MCP** 和 **anthropics/skills 的 docx Skill**。

Context7 的用途是查各种库的最新文档。本次实际用它解析库 ID，再读取 FastAPI lifespan 的官方写法，效果直接，避免模型凭记忆写出过时 API。常驻开销实测约 +1 token；在 OpenCode V2 Code Mode 下 MCP 工具按需加载，基本可视为 0。风险是远程网络依赖、免费额度限制和网页内容的提示词注入。结论：**保留**，适合“查最新 API”这一明确痛点。

docx Skill 的用途是读取、创建和编辑 Word。本次实际读取 L3 提交材料，识别出 121 段落、11 张表格、3 张图片，以及姓名/学号/班级填写位。常驻开销约 +217 tokens，完全加载后工作会话会明显增加；它依赖 python-docx、LibreOffice 和 pandoc。风险是技能包较大、脚本以用户权限运行、外部文档不可信。结论：**保留但按需使用**，固定版本并先读源码。

两项都没有破坏现有测试，当前 **49 passed**；浏览器 E2E 也增加了 XSS 标题检查。docx Skill 评测时安装在 `.agents/skills/docx`；随后为保持应用源码整洁，整套文件归档到仓库外 `C:\Users\16999\ddl-tools\docx-skill`，并安装到全局配置 `C:\Users\16999\.config\opencode\skills\docx` 继续可用；提交包保留安装、调用和版本锁证据。
