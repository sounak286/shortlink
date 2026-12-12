"use client"

import { useState, type FormEvent } from "react"
import { ArrowRight, Check, ChevronDown, Copy, ExternalLink, Link2, LoaderCircle, SlidersHorizontal } from "lucide-react"

type CreatedLink = { short_url: string; long_url: string }

export function LinkForm({ apiUrl }: { apiUrl: string | null }) {
  const [destination, setDestination] = useState("")
  const [alias, setAlias] = useState("")
  const [expiry, setExpiry] = useState("")
  const [showOptions, setShowOptions] = useState(false)
  const [result, setResult] = useState<CreatedLink | null>(null)
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(false)
  const [copied, setCopied] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError("")
    setResult(null)
    setCopied(false)
    if (!apiUrl) {
      setError("Connect your deployed API before creating a link.")
      return
    }
    let url: URL
    try {
      url = new URL(destination)
      if (!["http:", "https:"].includes(url.protocol) || url.username || url.password) throw new Error()
    } catch {
      setError("Enter a valid URL beginning with http:// or https://.")
      return
    }
    if (alias && (!/^[a-zA-Z0-9]{1,32}$/.test(alias) || alias.toLowerCase() === "shorten")) {
      setError("Your custom ending must be 1–32 letters or numbers and cannot be ‘shorten’.")
      return
    }
    setBusy(true)
    try {
      const payload: { long_url: string; custom_alias?: string; ttl_days?: number } = { long_url: destination }
      if (alias) payload.custom_alias = alias
      if (expiry) payload.ttl_days = Number(expiry)
      const response = await fetch(`${apiUrl}/shorten`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
        signal: AbortSignal.timeout(15000),
      })
      const body = await response.json().catch(() => ({}))
      if (!response.ok) {
        if (response.status === 409) throw new Error("That custom ending is already taken. Try another one.")
        if (response.status === 429) throw new Error("Too many requests. Please wait a moment and try again.")
        throw new Error(typeof body.message === "string" ? body.message : "Could not create your link. Please try again.")
      }
      if (typeof body.short_url !== "string" || typeof body.long_url !== "string") throw new Error("The service returned an unexpected response.")
      const shortUrl = new URL(body.short_url)
      if (!["http:", "https:"].includes(shortUrl.protocol)) throw new Error("The service returned an invalid link.")
      setResult({ short_url: body.short_url, long_url: body.long_url })
    } catch (err) {
      setError(err instanceof TypeError || (err instanceof DOMException && err.name === "TimeoutError") ? "Could not reach the link service. Check the API connection and try again." : err instanceof Error ? err.message : "Something went wrong. Please try again.")
    } finally {
      setBusy(false)
    }
  }

  async function copyLink() {
    if (!result) return
    try {
      await navigator.clipboard.writeText(result.short_url)
      setCopied(true)
    } catch {
      setError("Could not copy automatically. Select and copy the link instead.")
    }
  }

  return (
    <section className="form-card" aria-labelledby="form-title">
      <div className="card-topline"><span className="card-icon"><Link2 size={19} aria-hidden="true" /></span><span>THE LINK SHORTENER</span><span className="card-index">01 / CREATE</span></div>
      <div className="form-intro"><h2 id="form-title">Make it short.</h2><p>Paste a long URL below and make it a little easier to share.</p></div>
      <form onSubmit={handleSubmit} noValidate>
        <div className="field"><label htmlFor="destination">Your long URL <span>*</span></label><div className="input-wrap"><Link2 size={19} aria-hidden="true" /><input id="destination" type="url" inputMode="url" autoComplete="url" placeholder="https://example.com/something-long" maxLength={2048} value={destination} onChange={(event) => setDestination(event.target.value)} required aria-describedby="url-help" /></div><p className="field-help" id="url-help">The page you want your short link to lead to.</p></div>
        <button type="button" className="options-toggle" aria-expanded={showOptions} aria-controls="advanced-options" onClick={() => setShowOptions(!showOptions)}><span><SlidersHorizontal size={17} aria-hidden="true" /> Customize your link <span className="optional">optional</span></span><ChevronDown size={17} className={showOptions ? "chevron open" : "chevron"} aria-hidden="true" /></button>
        {showOptions && <div className="advanced-options" id="advanced-options"><div className="field"><label htmlFor="alias">Custom ending</label><input id="alias" className="standalone-input" placeholder="e.g. mylink" maxLength={32} value={alias} onChange={(event) => setAlias(event.target.value)} aria-describedby="alias-help" /><p className="field-help" id="alias-help">Letters and numbers only, up to 32 characters.</p></div><div className="field"><label htmlFor="expiry">Link expiration</label><select id="expiry" className="standalone-input" value={expiry} onChange={(event) => setExpiry(event.target.value)}><option value="">No expiration</option><option value="1">After 1 day</option><option value="7">After 7 days</option><option value="30">After 30 days</option><option value="365">After 1 year</option></select></div></div>}
        <button className="submit-button" type="submit" disabled={busy}>{busy ? <><LoaderCircle className="spin" size={18} aria-hidden="true" /> Creating your link</> : <>Shorten my link <ArrowRight size={19} aria-hidden="true" /></>}</button>
        {error && <p className="form-error" role="alert">{error}</p>}
        {!apiUrl && <p className="setup-note"><strong>One last step:</strong> Set <code>SHORTENER_API_URL</code> to your deployed AWS API URL in project Vars to enable link creation.</p>}
      </form>
      {result && <div className="result" aria-live="polite"><div className="result-heading"><span className="success-icon"><Check size={16} aria-hidden="true" /></span><div><strong>Your link is ready.</strong><p>Small link, big possibilities.</p></div></div><div className="result-link"><a href={result.short_url} target="_blank" rel="noopener noreferrer">{result.short_url}<ExternalLink size={14} aria-hidden="true" /></a><button type="button" onClick={copyLink} aria-label={copied ? "Link copied" : "Copy short link"}>{copied ? <Check size={17} /> : <Copy size={17} />}<span>{copied ? "Copied" : "Copy"}</span></button></div></div>}
      <div className="card-footer"><span><span className="status-dot" /> SIMPLE BY DESIGN</span><span>MADE FOR SHARING <ArrowRight size={14} aria-hidden="true" /></span></div>
    </section>
  )
}
