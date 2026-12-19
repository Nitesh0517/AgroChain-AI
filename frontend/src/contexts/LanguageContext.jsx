import React, { createContext, useContext, useState } from 'react'

const TRANSLATIONS = {
  en: {
    overview: 'Overview',
    market: 'Market Intelligence',
    prediction: 'Price Prediction',
    quality: 'Crop Quality',
    spoilage: 'Spoilage Risk',
    logistics: 'Smart Logistics',
    assistant: 'AI Assistant',
    myFarm: 'My Farm',
    analytics: 'Analytics',
    settings: 'Settings',
    admin: 'Admin & Data',
    tagline: 'From Farm to Market, Powered by Intelligence.',
    searchPlaceholder: 'Search crops, markets, modules...',
    logout: 'Logout',
    welcome: 'Welcome back',
  },
  hi: {
    overview: 'डैशबोर्ड',
    market: 'मंडी भाव',
    prediction: 'मूल्य पूर्वानुमान',
    quality: 'फसल गुणवत्ता',
    spoilage: 'खराबी जोखिम',
    logistics: 'स्मार्ट लॉजिस्टिक्स',
    assistant: 'AI सहायक',
    myFarm: 'मेरा खेत',
    analytics: 'विश्लेषण',
    settings: 'सेटिंग्स',
    admin: 'एडमिन व डेटा',
    tagline: 'खेत से बाज़ार तक, बुद्धिमत्ता द्वारा संचालित।',
    searchPlaceholder: 'फसल, मंडी या मॉड्यूल खोजें...',
    logout: 'लॉगआउट',
    welcome: 'नमस्ते',
  },
  bn: {
    overview: 'ওভারভিউ',
    market: 'বাজার তথ্য',
    prediction: 'দাম পূর্বাভাস',
    quality: 'ফসলের মান',
    spoilage: 'পচন ঝুঁকি',
    logistics: 'স্মার্ট পরিবহন',
    assistant: 'AI সহায়ক',
    myFarm: 'আমার খামার',
    analytics: 'বিশ্লেষণ',
    settings: 'সেটিংস',
    admin: 'অ্যাডমিন ও ডেটা',
    tagline: 'খামার থেকে বাজার, বুদ্ধিমত্তার শক্তিতে।',
    searchPlaceholder: 'ফসল, বাজার বা মডিউল খুঁজুন...',
    logout: 'লগআউট',
    welcome: 'স্বাগতম',
  },
}

const LanguageContext = createContext(null)

export function LanguageProvider({ children }) {
  const [language, setLanguageState] = useState(() => localStorage.getItem('agrochain_lang') || 'en')

  const setLanguage = (lang) => {
    setLanguageState(lang)
    localStorage.setItem('agrochain_lang', lang)
  }

  const t = (key) => TRANSLATIONS[language]?.[key] || TRANSLATIONS.en[key] || key

  return (
    <LanguageContext.Provider value={{ language, setLanguage, t }}>
      {children}
    </LanguageContext.Provider>
  )
}

export function useLanguage() {
  const ctx = useContext(LanguageContext)
  if (!ctx) throw new Error('useLanguage must be used inside LanguageProvider')
  return ctx
}
