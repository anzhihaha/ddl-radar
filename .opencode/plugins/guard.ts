import type { Plugin } from "@opencode-ai/plugin"

const RM = /\brm\s(?=[^;&|]*-\w*[rR])(?=[^;&|]*-\w*f)/
const PS = /Remove-Item\b(?=.*-Recurse)(?=.*-Force)/i
const ENV = /(^|[\\/])\.env$/

export const Guard: Plugin = async () => ({
  "tool.execute.before": async (input, output) => {
    const cmd = String(output.args?.command ?? input.args?.command ?? "")
    const file = String(
      output.args?.filePath ?? input.args?.filePath ?? output.args?.path ?? ""
    )
    if (
      ["bash", "shell"].includes(String(input.tool)) &&
      (RM.test(cmd) || PS.test(cmd))
    ) {
      throw new Error("已拦截：禁止执行 rm -rf / Remove-Item -Recurse -Force 类命令")
    }
    if (
      ["edit", "write", "patch"].includes(String(input.tool)) &&
      ENV.test(file)
    ) {
      throw new Error("已拦截：.env 存放密钥，禁止 AI 修改")
    }
  },
})
