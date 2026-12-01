import { createContext, useContext, useState, type ReactNode } from 'react'
import type { Level } from '../types'

export type Lang = 'en' | 'ta'
// Tamil copy covers critical emergency information only; have a native speaker review before real use.
const T = {
  en: {
    level: { LOW: 'Low', MODERATE: 'Moderate', HIGH: 'High', CRITICAL: 'Critical' } as Record<Level, string>,
    alert: (l: string) => `Flood risk is ${l}. Follow instructions from local authorities and move to higher ground if advised.`,
    sos: 'Emergency help request', sosHint: 'If life is in danger, call your local emergency number first.',
  },
  ta: {
    level: { LOW: 'குறைவு', MODERATE: 'மிதமானது', HIGH: 'அதிகம்', CRITICAL: 'மிகவும் ஆபத்தானது' } as Record<Level, string>,
    alert: (l: string) => `வெள்ள அபாயம்: ${l}. உள்ளூர் அதிகாரிகளின் அறிவுறுத்தலைப் பின்பற்றுங்கள்; தேவைப்பட்டால் உயரமான பகுதிக்குச் செல்லுங்கள்.`,
    sos: 'அவசர உதவி கோரிக்கை', sosHint: 'உயிருக்கு ஆபத்து இருந்தால் முதலில் உள்ளூர் அவசர எண்ணை அழைக்கவும்.',
  },
}
const Ctx = createContext<{ lang: Lang; setLang: (l: Lang) => void; t: typeof T.en }>({ lang: 'en', setLang: () => {}, t: T.en })
export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>((localStorage.getItem('rm_lang') as Lang) || 'en')
  const setLang = (l: Lang) => { localStorage.setItem('rm_lang', l); document.documentElement.lang = l; setLangState(l) }
  return <Ctx.Provider value={{ lang, setLang, t: T[lang] }}>{children}</Ctx.Provider>
}
export const useLang = () => useContext(Ctx)
