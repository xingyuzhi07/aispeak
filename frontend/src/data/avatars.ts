import type { AvatarValue } from '../types'

export interface AvatarPreset {
  id: string
  name: string
  bg: string
  svg: string
}

const svg = (bg: string, content: string) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" aria-hidden="true" focusable="false"><rect width="120" height="120" rx="60" fill="${bg}"/><g stroke="#4b3b34" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">${content}</g></svg>`

export const avatarPresets: AvatarPreset[] = [
  {
    id: 'fox', name: '小狐狸', bg: '#ffe3cf',
    svg: svg('#ffe3cf', '<path d="M31 46 27 20l25 15M89 46l4-26-25 15" fill="#e98555"/><path d="M35 43c8-12 42-12 50 0l4 25c-3 23-20 33-29 33S34 91 31 68z" fill="#f39a68"/><path d="M38 60c7 2 15 11 22 27 7-16 15-25 22-27 3 22-8 34-22 34S35 82 38 60z" fill="#fff7e9"/><path d="M46 58h1M73 58h1"/><circle cx="41" cy="70" r="5" fill="#f5a5a0" stroke="none"/><circle cx="79" cy="70" r="5" fill="#f5a5a0" stroke="none"/><path d="m56 72 4 3 4-3-4-3z" fill="#4b3b34"/><path d="M60 75v4m-5 0c3 3 7 3 10 0" fill="none"/><path d="m86 26 2-5m4 10 5-2" fill="none" stroke="#fff7e9"/>'),
  },
  {
    id: 'cat', name: '奶油猫', bg: '#f7e8c8',
    svg: svg('#f7e8c8', '<path d="M34 45 32 23l21 13M86 45l2-22-21 13" fill="#e8c996"/><path d="m36 30 2 12 10-7zM84 30l-2 12-10-7z" fill="#f2b6a4" stroke="none"/><path d="M31 59c0-23 13-32 29-32s29 9 29 32v13c0 19-13 29-29 29S31 91 31 72z" fill="#f3d9a8"/><path d="M45 58h2M73 58h2"/><path d="m56 68 4 3 4-3-4-2z" fill="#c77f72"/><path d="M60 71v4m-6 0c4 4 8 4 12 0M39 69l-14-3m14 10-15 3M81 69l14-3m-14 10 15 3" fill="none"/><circle cx="43" cy="68" r="5" fill="#eeb0a1" stroke="none"/><circle cx="77" cy="68" r="5" fill="#eeb0a1" stroke="none"/><path d="m52 37 8 7 8-7" fill="none" stroke="#fff5df"/>'),
  },
  {
    id: 'panda', name: '圆圆熊猫', bg: '#e5edda',
    svg: svg('#e5edda', '<circle cx="36" cy="38" r="15" fill="#4a4640"/><circle cx="84" cy="38" r="15" fill="#4a4640"/><path d="M28 62c0-25 14-36 32-36s32 11 32 36v10c0 20-14 31-32 31S28 92 28 72z" fill="#fffaf0"/><path d="M37 55c2-10 15-12 20-3 4 9-3 20-12 18-8-1-10-8-8-15zM83 55c-2-10-15-12-20-3-4 9 3 20 12 18 8-1 10-8 8-15z" fill="#55504a" stroke="none"/><circle cx="47" cy="57" r="3" fill="#fff" stroke="none"/><circle cx="73" cy="57" r="3" fill="#fff" stroke="none"/><path d="m55 73 5 3 5-3-5-3z" fill="#4b3b34"/><path d="M60 76v4m-6 0c4 4 8 4 12 0" fill="none"/><circle cx="39" cy="78" r="5" fill="#f0b3a4" stroke="none"/><circle cx="81" cy="78" r="5" fill="#f0b3a4" stroke="none"/><path d="m91 22 2-6m3 10 6-2" fill="none" stroke="#8ca87c"/>'),
  },
  {
    id: 'shiba', name: '柴犬', bg: '#ffe8d2',
    svg: svg('#ffe8d2', '<path d="M33 45 30 21l24 16M87 45l3-24-24 16" fill="#c9834f"/><path d="m36 29 2 12 10-6zM84 29l-2 12-10-6z" fill="#f3c1aa" stroke="none"/><path d="M29 61c0-23 14-34 31-34s31 11 31 34v12c0 19-14 29-31 29S29 92 29 73z" fill="#d99a62"/><path d="M36 65c8-2 15 5 24 23 9-18 16-25 24-23 1 19-9 30-24 30S35 84 36 65z" fill="#fff4df"/><path d="M44 56h2M74 56h2"/><path d="m54 68 6 4 6-4-6-3z" fill="#4b3b34"/><path d="M60 72v5m-7 0c4 5 10 5 14 0" fill="none"/><circle cx="41" cy="69" r="5" fill="#eeb09d" stroke="none"/><circle cx="79" cy="69" r="5" fill="#eeb09d" stroke="none"/><path d="M49 42c7 4 15 4 22 0" fill="none" stroke="#f7d6ac"/>'),
  },
  {
    id: 'rabbit', name: '云朵兔', bg: '#f2e5ed',
    svg: svg('#f2e5ed', '<path d="M43 46C31 31 33 8 43 8c11 0 15 24 13 39M77 46c12-15 10-38 0-38-11 0-15 24-13 39" fill="#fff8ed"/><path d="M45 36c-5-10-5-20-2-21 4 0 7 12 7 22M75 36c5-10 5-20 2-21-4 0-7 12-7 22" fill="none" stroke="#eeb4b4"/><path d="M29 65c0-22 13-33 31-33s31 11 31 33v8c0 19-13 29-31 29S29 92 29 73z" fill="#fffaf2"/><path d="M45 59h2M73 59h2"/><path d="m56 69 4 3 4-3-4-2z" fill="#d79596"/><path d="M60 72v4m-6 0c4 4 8 4 12 0" fill="none"/><circle cx="41" cy="71" r="6" fill="#f2b9ba" stroke="none"/><circle cx="79" cy="71" r="6" fill="#f2b9ba" stroke="none"/><path d="m53 85 7 5 7-5" fill="#f2c6c2"/><circle cx="91" cy="26" r="3" fill="#fff" stroke="none"/>'),
  },
  {
    id: 'penguin', name: '小企鹅', bg: '#dcebea',
    svg: svg('#dcebea', '<path d="M28 61c0-27 13-41 32-41s32 14 32 41v17c0 17-13 26-32 26S28 95 28 78z" fill="#3f5554"/><path d="M37 59c0-18 9-25 16-25 5 0 7 5 7 5s2-5 7-5c7 0 16 7 16 25v19c0 13-10 19-23 19S37 91 37 78z" fill="#fff8e9"/><path d="M45 54h2M73 54h2"/><path d="m52 63 8-5 8 5-8 7z" fill="#e8a45f"/><circle cx="42" cy="67" r="5" fill="#efb2a4" stroke="none"/><circle cx="78" cy="67" r="5" fill="#efb2a4" stroke="none"/><path d="m45 99-9 5h18l3-5M75 99l9 5H66l-3-5" fill="#e8a45f"/><path d="M36 36c6-9 14-12 24-12" fill="none" stroke="#718887"/><circle cx="91" cy="25" r="4" fill="#fff" stroke="none"/>'),
  },
  {
    id: 'bear', name: '蜂蜜熊', bg: '#f4e4c7',
    svg: svg('#f4e4c7', '<circle cx="35" cy="38" r="15" fill="#b98559"/><circle cx="85" cy="38" r="15" fill="#b98559"/><circle cx="35" cy="38" r="7" fill="#e8b58c" stroke="none"/><circle cx="85" cy="38" r="7" fill="#e8b58c" stroke="none"/><path d="M27 62c0-24 14-35 33-35s33 11 33 35v10c0 20-14 31-33 31S27 92 27 72z" fill="#c89567"/><ellipse cx="60" cy="74" rx="21" ry="18" fill="#f5d8ac"/><path d="M44 55h2M74 55h2"/><path d="m54 68 6 4 6-4-6-3z" fill="#4b3b34"/><path d="M60 72v5m-7 0c4 4 10 4 14 0" fill="none"/><circle cx="39" cy="68" r="5" fill="#e9a18e" stroke="none"/><circle cx="81" cy="68" r="5" fill="#e9a18e" stroke="none"/><path d="m84 20 3 5 6 1-4 4 1 6-6-3-5 3 1-6-4-4 6-1z" fill="#f7d675" stroke="none"/>'),
  },
  {
    id: 'frog', name: '青团蛙', bg: '#e2efd4',
    svg: svg('#e2efd4', '<circle cx="40" cy="42" r="16" fill="#91bd78"/><circle cx="80" cy="42" r="16" fill="#91bd78"/><path d="M27 65c0-22 14-32 33-32s33 10 33 32v8c0 19-14 29-33 29S27 92 27 73z" fill="#9bc982"/><circle cx="40" cy="41" r="9" fill="#fff9e9"/><circle cx="80" cy="41" r="9" fill="#fff9e9"/><path d="M39 42h2M79 42h2"/><path d="M51 62h2M67 62h2M42 73c10 12 26 12 36 0" fill="none"/><circle cx="38" cy="70" r="6" fill="#eeb09d" stroke="none"/><circle cx="82" cy="70" r="6" fill="#eeb09d" stroke="none"/><path d="M49 86c7 4 15 4 22 0" fill="none" stroke="#6a9e5b"/><path d="m91 22 2-6m3 10 6-2" fill="none" stroke="#fff"/>'),
  },
  {
    id: 'deer', name: '小鹿', bg: '#f3e7d5',
    svg: svg('#f3e7d5', '<path d="M40 36 31 22m7 8-10-1m12-3 1-10M80 36l9-14m-7 8 10-1m-12-3-1-10" fill="none" stroke="#8b684c"/><path d="M35 47 20 35c-3 14 5 23 18 22M85 47l15-12c3 14-5 23-18 22" fill="#b98860"/><path d="M30 60c0-22 13-32 30-32s30 10 30 32v13c0 19-13 29-30 29S30 92 30 73z" fill="#c99b70"/><path d="M42 68c5 2 11 9 18 23 7-14 13-21 18-23 1 17-6 26-18 26S41 85 42 68z" fill="#f7e2bd"/><path d="M44 56h2M74 56h2"/><path d="m55 69 5 3 5-3-5-3z" fill="#4b3b34"/><path d="M60 72v4m-6 0c4 4 8 4 12 0" fill="none"/><circle cx="40" cy="68" r="5" fill="#e8a695" stroke="none"/><circle cx="80" cy="68" r="5" fill="#e8a695" stroke="none"/><circle cx="48" cy="39" r="3" fill="#f8e8cb" stroke="none"/><circle cx="72" cy="39" r="3" fill="#f8e8cb" stroke="none"/>'),
  },
  {
    id: 'dino', name: '小恐龙', bg: '#e0eddc',
    svg: svg('#e0eddc', '<path d="m42 29 4-13 10 10 8-14 8 15 12-8 1 16" fill="#e9a47e"/><path d="M27 62c0-25 14-37 33-37s33 12 33 37v11c0 20-14 30-33 30S27 93 27 73z" fill="#80b892"/><path d="M39 70c5-11 14-15 21-15s16 4 21 15v12c-5 12-14 15-21 15s-16-3-21-15z" fill="#c8dfad" stroke="none"/><path d="M43 52h2M75 52h2"/><circle cx="43" cy="52" r="5" fill="#fff" stroke="none"/><circle cx="75" cy="52" r="5" fill="#fff" stroke="none"/><path d="M43 52h2M75 52h2M52 67h2M66 67h2M47 78c8 7 18 7 26 0" fill="none"/><circle cx="38" cy="68" r="5" fill="#e9a495" stroke="none"/><circle cx="82" cy="68" r="5" fill="#e9a495" stroke="none"/><path d="m83 91 10 5-8 6" fill="#80b892"/>'),
  },
]

export const defaultAvatarPreset = avatarPresets[0]

export function getAvatarPreset(presetId: string) {
  return avatarPresets.find((preset) => preset.id === presetId)
}

export function fallbackAvatar(email = '', nickname = ''): AvatarValue {
  const source = `${email.trim().toLowerCase()}|${nickname.trim()}`
  let hash = 0
  for (let index = 0; index < source.length; index += 1) {
    hash = (hash * 31 + source.charCodeAt(index)) >>> 0
  }
  return { kind: 'preset', presetId: avatarPresets[hash % avatarPresets.length].id }
}
