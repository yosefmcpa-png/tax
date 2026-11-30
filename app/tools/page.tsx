'use client'

import dynamic from 'next/dynamic'

const StandaloneHome = dynamic(() => import('@/components/home/HomeClient').then(m => m.StandaloneHome), { ssr: false })

export default function ToolsPage() {
  return <StandaloneHome />
}
