import React, { useEffect, useRef, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { MessageSquareText, Send, Sparkles, Plus, Globe, Loader2 } from 'lucide-react'
import api, { extractErrorMessage } from '../../services/api'
import SourceBadge from '../../components/SourceBadge'
import { ErrorBanner } from '../../components/UIHelpers'
import { useLanguage } from '../../contexts/LanguageContext'

const SAMPLE_PROMPTS = [
  { lang: 'en', label: 'EN', text: 'Which nearby mandi has a better tomato price?' },
  { lang: 'en', label: 'EN', text: 'How should I store harvested potatoes?' },
  { lang: 'hi', label: 'हिन्दी', text: 'मेरी फसल को खराब होने से कैसे बचाएं?' },
  { lang: 'bn', label: 'বাংলা', text: 'আমার টমেটো কোথায় বিক্রি করলে ভালো দাম পাব?' },
]

function renderFormattedText(text) {
  if (!text) return null
  const tokens = text.split(/(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g)
  return tokens.map((tok, i) => {
    if (tok.startsWith('**') && tok.endsWith('**')) {
      return <strong key={i} className="font-bold text-forest-900">{tok.slice(2, -2)}</strong>
    }
    if (tok.startsWith('*') && tok.endsWith('*')) {
      return <em key={i} className="italic">{tok.slice(1, -1)}</em>
    }
    if (tok.startsWith('`') && tok.endsWith('`')) {
      return <code key={i} className="rounded bg-forest-900/10 px-1 py-0.5 font-mono text-[12px]">{tok.slice(1, -1)}</code>
    }
    return <React.Fragment key={i}>{tok}</React.Fragment>
  })
}

export default function AssistantPage() {
  const { language, setLanguage } = useLanguage()
  const queryClient = useQueryClient()
  const bottomRef = useRef(null)

  const [conversationId, setConversationId] = useState(null)
  const [selectedCrop, setSelectedCrop] = useState('Tomato')
  const [input, setInput] = useState('')
  const [localMessages, setLocalMessages] = useState([])

  const { data: historyData } = useQuery({
    queryKey: ['assistant-history', conversationId],
    queryFn: async () =>
      (await api.get('/api/assistant/history', { params: conversationId ? { conversation_id: conversationId } : {} })).data,
  })

  useEffect(() => {
    if (historyData?.messages && historyData.messages.length >= 0) {
      setLocalMessages(historyData.messages)
      if (!conversationId && historyData.active_conversation_id) {
        setConversationId(historyData.active_conversation_id)
      }
    }
  }, [historyData])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [localMessages])

  const sendMutation = useMutation({
    mutationFn: async (text) =>
      (
        await api.post('/api/assistant/chat', {
          message: text,
          language,
          conversation_id: conversationId,
          selected_crop: selectedCrop,
        })
      ).data,
    onSuccess: (data) => {
      setConversationId(data.conversation_id)
      setLocalMessages((prev) => [...prev, data.user_message, data.assistant_message])
      queryClient.invalidateQueries({ queryKey: ['assistant-history'] })
    },
  })

  const handleSend = (e, overrideText = null, overrideLang = null) => {
    e?.preventDefault()
    const msg = (overrideText ?? input).trim()
    if (!msg) return
    if (overrideLang) setLanguage(overrideLang)
    setInput('')
    sendMutation.mutate(msg)
  }

  const startNewChat = () => {
    setConversationId(null)
    setLocalMessages([])
  }

  const geminiLive = historyData?.gemini_configured

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-forest-900 flex items-center gap-2.5">
            <MessageSquareText className="h-6 w-6 text-emeraldBrand-600" />
            Multilingual Gemini AI Assistant
          </h1>
          <p className="text-sm text-[#586D63] mt-1">
            Context-aware agricultural advisor supporting English, Hindi (हिन्दी), and Bengali (বাংলা).
          </p>
        </div>
        <SourceBadge source={geminiLive ? 'GEMINI LIVE' : 'FAQ FALLBACK'} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 h-[calc(100vh-210px)] min-h-[540px]">
        {/* Conversation Sidebar */}
        <div className="hidden lg:flex lg:col-span-3 agro-card flex-col overflow-hidden">
          <div className="p-4 border-b border-[#EDF1EA] flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-forest-800">Chats</span>
            <button onClick={startNewChat} className="inline-flex items-center gap-1 text-xs font-semibold text-emeraldBrand-600 hover:underline">
              <Plus className="h-3.5 w-3.5" /> New
            </button>
          </div>
          <div className="flex-1 overflow-y-auto p-2 space-y-1">
            {(historyData?.conversations || []).map((c) => (
              <button
                key={c.id}
                onClick={() => setConversationId(c.id)}
                className={`w-full text-left rounded-xl px-3 py-2.5 text-xs transition ${
                  conversationId === c.id ? 'bg-forest-800 text-white' : 'hover:bg-cream-100 text-forest-900'
                }`}
              >
                <div className="font-semibold truncate">{c.title}</div>
                <div className={`text-[10px] mt-0.5 uppercase ${conversationId === c.id ? 'text-emerald-200' : 'text-[#6E8077]'}`}>
                  {c.language}
                </div>
              </button>
            ))}
            {(!historyData?.conversations || historyData.conversations.length === 0) && (
              <p className="p-4 text-xs text-[#6E8077] text-center">No chats yet. Ask your first question!</p>
            )}
          </div>
        </div>

        {/* Main Chat Area */}
        <div className="lg:col-span-9 agro-card flex flex-col overflow-hidden">
          {/* Chat toolbar */}
          <div className="px-4 py-3 border-b border-[#EDF1EA] bg-cream-50 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xs font-semibold text-forest-900">
              <Sparkles className="h-4 w-4 text-gold-500" />
              <span>Context Crop:</span>
              <select value={selectedCrop} onChange={(e) => setSelectedCrop(e.target.value)} className="rounded-lg border border-[#D8E0D4] bg-white px-2 py-1 text-xs">
                {['Tomato', 'Potato', 'Onion', 'Mango', 'Banana', 'Apple', 'Rice', 'Wheat'].map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>
            <div className="flex items-center gap-1.5">
              <Globe className="h-3.5 w-3.5 text-forest-700" />
              {[
                { code: 'en', label: 'English' },
                { code: 'hi', label: 'हिन्दी' },
                { code: 'bn', label: 'বাংলা' },
              ].map((l) => (
                <button
                  key={l.code}
                  onClick={() => setLanguage(l.code)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                    language === l.code ? 'bg-forest-800 text-white' : 'bg-white border border-[#DCE3D8] text-forest-800'
                  }`}
                >
                  {l.label}
                </button>
              ))}
            </div>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {localMessages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center space-y-5 py-8">
                <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-forest-900 text-emeraldBrand-400 shadow-glow">
                  <Sparkles className="h-6 w-6" />
                </div>
                <div className="space-y-1 max-w-md">
                  <h3 className="text-base font-extrabold text-forest-900">Ask AgroChain AI in Your Language</h3>
                  <p className="text-xs text-[#5E7269]">
                    {geminiLive
                      ? 'Connected to live Google Gemini API with your farm & mandi context.'
                      : 'Running built-in context-aware multilingual FAQ fallback. Add GEMINI_API_KEY in backend/.env to enable live Gemini responses.'}
                  </p>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 w-full max-w-xl">
                  {SAMPLE_PROMPTS.map((p, idx) => (
                    <button
                      key={idx}
                      onClick={() => handleSend(null, p.text, p.lang)}
                      className="rounded-xl border border-[#DCE3D8] bg-cream-50 hover:bg-emerald-50 hover:border-emeraldBrand-400 p-3 text-left transition"
                    >
                      <span className="inline-block rounded bg-forest-800/10 px-1.5 py-0.5 text-[9.5px] font-bold text-forest-800 mb-1">{p.label}</span>
                      <div className="text-xs font-medium text-forest-900">{p.text}</div>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              localMessages.map((m) => (
                <div key={m.id} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div
                    className={`max-w-[82%] rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
                      m.role === 'user'
                        ? 'bg-forest-800 text-white rounded-br-sm'
                        : 'bg-cream-100 border border-[#E0E6DC] text-[#11211B] rounded-bl-sm'
                    }`}
                  >
                    <div>{m.role === 'assistant' ? renderFormattedText(m.content) : m.content}</div>
                    {m.role === 'assistant' && (
                      <div className="mt-2 pt-1.5 border-t border-[#D8E0D4]/60 flex items-center justify-between gap-2 text-[10px] text-[#64786F]">
                        <span>Mode: {m.source_mode}</span>
                        <span className="uppercase">{m.language}</span>
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
            {sendMutation.isPending && (
              <div className="flex justify-start">
                <div className="inline-flex items-center gap-2 rounded-2xl bg-cream-100 border border-[#E0E6DC] px-4 py-2.5 text-xs text-[#556A61]">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-emeraldBrand-600" />
                  Preparing advisory response...
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {sendMutation.isError && (
            <div className="px-4 pb-2">
              <ErrorBanner message={extractErrorMessage(sendMutation.error)} />
            </div>
          )}

          {/* Input */}
          <form onSubmit={handleSend} className="p-3.5 border-t border-[#EDF1EA] bg-white flex items-center gap-2">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                language === 'hi'
                  ? 'मंडी भाव, भंडारण या परिवहन के बारे में पूछें...'
                  : language === 'bn'
                  ? 'বাজারদর, সংরক্ষণ বা পরিবহন সম্পর্কে জিজ্ঞাসা করুন...'
                  : 'Ask about mandi prices, storage tips, spoilage, or transport...'
              }
              className="agro-input flex-1"
            />
            <button type="submit" disabled={sendMutation.isPending || !input.trim()} className="agro-btn-emerald px-4 py-2.5 shrink-0">
              <Send className="h-4 w-4" />
              <span className="hidden sm:inline">Send</span>
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
