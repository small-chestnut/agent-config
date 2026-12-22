// VS Code の拡張機能で開いた task-team の会話の応答を、役割に決めた effort で送る mod。
// 仕様は docs/specs/keep_role_effort_in_vscode.ts.md。
import type { Register } from 'claude-code'

// skill task-team-lead の開始の行と同じ値にする。(ADR 0207-1・0207-3)
const ROLE_EFFORT = {
  'task-team-lead': 'high',
  'task-team-se': 'high',
  'task-team-pg': 'low',
  'task-team-qa': 'high',
} as const

type Role = keyof typeof ROLE_EFFORT

// 利用者が / で打って読ませた skill の行に出る形
const TYPED_SKILL = /<command-name>\/(?:[^<]*:)?(task-team-[a-z]+)<\/command-name>/

// $.fs.read が1回で返せる大きさ
const CHUNK = 4 * 1024 * 1024

// 実行環境にはあるが、mod の型の lib(es2023)には無い。1バイトずつの変換は、大きい記録で何秒もかかる。
const { fromBase64 } = Uint8Array as unknown as { fromBase64: (base64: string) => Uint8Array }

function asRole(name: string | undefined): Role | undefined {
  return name !== undefined && Object.hasOwn(ROLE_EFFORT, name) ? (name as Role) : undefined
}

// 会話の記録の1行が役割の skill を読んだ行なら、その役割
function roleReadBy(line: string): Role | undefined {
  if (!line.includes('task-team-')) return undefined
  let row
  try {
    row = JSON.parse(line)
  } catch {
    return undefined // 飛ばした長い行の残り
  }
  const content = row?.message?.content
  if (row?.type === 'user' && typeof content === 'string') {
    return asRole(TYPED_SKILL.exec(content)?.[1])
  }
  if (row?.type !== 'assistant' || !Array.isArray(content)) return undefined
  let role: Role | undefined
  for (const block of content) {
    if (block?.type !== 'tool_use' || block.name !== 'Skill') continue
    role = asRole(String(block.input?.skill).split(':').pop()) ?? role
  }
  return role
}

export const register: Register = on => {
  // 会話の記録をどこまで読んだかと、そこまでで分かった役割
  let path = ''
  let offset = 0
  let role: Role | undefined

  on('turn.step', async function* ($, e, next) {
    if (e.agentId !== undefined || (await $.env.get('CLAUDE_CODE_ENTRYPOINT')) !== 'claude-vscode') {
      return yield* next(e)
    }

    const { transcriptPath } = await $.session.info()
    const size = transcriptPath
      ? await $.fs.stat(transcriptPath).then(stat => stat.size, () => 0)
      : 0
    if (transcriptPath !== path || size < offset) {
      // /clear などで記録が替わったら、前の役割を引き継がない
      path = transcriptPath
      offset = 0
      role = undefined
    }

    while (offset < size) {
      const { base64 } = await $.fs.read(path, { as: 'bytes', offset, length: CHUNK })
      const bytes = fromBase64(base64)
      const end = bytes.lastIndexOf(10) + 1
      if (end === 0) {
        if (bytes.length < CHUNK) break // 書きかけの行は、次の応答で読む
        offset += bytes.length // CHUNK に収まらない行は飛ばす
        continue
      }
      for (const line of new TextDecoder().decode(bytes.subarray(0, end)).split('\n')) {
        role = roleReadBy(line) ?? role
      }
      offset += end
    }

    return yield* next(role ? { ...e, effort: ROLE_EFFORT[role] } : e)
  })
}
