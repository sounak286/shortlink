import { ArrowDownRight, ArrowUpRight, Link2, MousePointer2, Sparkles } from "lucide-react"
import { LinkForm } from "@/components/link-form"

export const dynamic = "force-dynamic"

function getApiUrl(): string | null {
  const value = process.env.SHORTENER_API_URL?.trim()
  if (!value) return null
  try {
    const url = new URL(value)
    if (url.protocol !== "https:" || url.username || url.password || url.search || url.hash) return null
    return url.toString().replace(/\/+$/, "")
  } catch {
    return null
  }
}

export default function Page() {
  return (
    <main className="site-shell font-sans">
      <header className="site-header"><a href="/" className="brand" aria-label="Shortform home"><span className="brand-mark"><Link2 size={21} strokeWidth={2.5} aria-hidden="true" /></span><span>shortform<span className="brand-period">.</span></span></a><span className="header-note">A LITTLE LESS LINK. A LOT MORE YOU.</span><a className="header-link" href="#how-it-works">HOW IT WORKS <ArrowUpRight size={15} aria-hidden="true" /></a></header>
      <div className="page-content"><section className="hero"><div className="hero-copy"><div className="eyebrow"><span className="eyebrow-line" /> YOUR LINKS, SIMPLIFIED</div><h1>Good things<br />come in <span>short</span><br />links<span className="hero-period">.</span></h1><p className="hero-description">Long URL? Give it a shorter story. Create a clean, easy-to-share link in just a few seconds.</p><div className="hero-signoff"><span className="signoff-icon"><ArrowDownRight size={20} aria-hidden="true" /></span><span>LESS TO TYPE.<br /><strong>MORE TO SHARE.</strong></span></div></div><LinkForm apiUrl={getApiUrl()} /></section>
        <section className="how-section" id="how-it-works" aria-labelledby="how-title"><div className="section-label"><span>THE SHORT VERSION</span><span className="section-line" /><span>HOW IT WORKS</span></div><div className="how-content"><div className="how-heading"><h2 id="how-title">A small link.<br /><span>A simpler way.</span></h2><p>Everything you need to get from here to there.</p></div><div className="features"><article><span className="feature-icon"><Link2 size={19} aria-hidden="true" /></span><h3>Paste your link</h3><p>Start with any valid HTTP or HTTPS URL.</p></article><article><span className="feature-icon"><Sparkles size={19} aria-hidden="true" /></span><h3>Make it yours</h3><p>Add a custom ending or set an expiration.</p></article><article><span className="feature-icon"><MousePointer2 size={19} aria-hidden="true" /></span><h3>Share it anywhere</h3><p>Copy your new link and send it on its way.</p></article></div></div></section>
        <footer className="site-footer"><span>SHORTFORM <span className="brand-period">✳</span> A LITTLE LESS LINK.</span><span>MADE TO GO PLACES <ArrowUpRight size={14} aria-hidden="true" /></span></footer></div>
    </main>
  )
}
