// The question parser only emits supported explorer filters. Unmatched words remain visible.
export function interpret(input: string) {
  const filters: Record<string,string> = {}
  let rest = input.toLowerCase().replace(/[?]/g,'').trim()
  const rules: [RegExp,string,string][] = [
    [/\bassam\b/, 'state','Assam'], [/\bhimachal(?: pradesh)?\b/, 'state','Himachal Pradesh'],
    [/\b(?:single|only one|one|1)[ -]bid(?:der)?s?\b/,'flag','1'],
    [/\bshort (?:bidding |bid )?windows?\b/,'flag','0'],
    [/\bvendor concentration\b/,'flag','2'], [/\brejected (?:competing )?bids?\b/,'flag','4'],
    [/\b(?:repeated amendments|corrigendum churn)\b/,'flag','5'],
    [/\bflagged\b/,'flag','any'], [/\b(?:largest|highest value|most expensive)\b/,'sort','value'],
    [/\blatest\b/,'sort','latest']
  ]
  for (const [pattern,key,value] of rules) {
    if (!filters[key] && pattern.test(rest)) {
      filters[key] = value
      rest = rest.replace(pattern,' ')
    }
  }
  rest = rest.replace(/\b(?:over|above|more than|greater than)\s*₹?\s*(\d+(?:\.\d+)?)\s*(crores?|cr|lakhs?|lacs?|rupees?)?\b/, (_,n,unit) => {
    const amount = Number(n) * (/^c/.test(unit) ? 1e7 : /^l/.test(unit) ? 1e5 : 1)
    if (amount <= 0 || amount > 1e15) return _
    filters.above = String(Math.floor(amount))
    return ' '
  })
  rest = rest.replace(/\b(buyer|vendor)\s+"([^"]+)"/g, (_,key,value) => {
    filters[key] = value
    return ' '
  })
  const term = rest.replace(/\b(show|find|list|me|all|the|in|from|with|that|received|had|a|for|tenders?|contracts?|worth|which|are|and)\b/g,' ').replace(/\s+/g,' ').trim()
  if (term) filters.q = term
  return filters
}

const patterns: [string,RegExp][] = [
  ['Turnover requirement', /turnover|annual revenue/i],
  ['Brand or model reference', /brand|make and model|proprietary|authori[sz]ed dealer|OEM\b/i],
  ['Eligibility & experience', /eligib|qualif|prior experience|years? of experience/i],
  ['Estimated value', /estimated (?:contract |tender |project )?(?:cost|value|amount)|tender value/i],
  ['Specifications & quantities', /specifications?|bill of quantities|\bBOQ\b|quantity|technical requirements/i],
  ['Submission deadline', /submission (?:end|deadline|closing)|last date|closing date/i]
]
export function passages(lines:string[]) {
  return lines.flatMap((line,i) => {
    const labels = patterns.filter(([,re])=>re.test(line)).map(([label])=>label)
    return labels.length ? [{label:labels.join(' · '), quote:lines.slice(i,i+2).join(' ').slice(0,500)}] : []
  })
}


/** Short overlapping windows never combine text from different source pages. */
export function splitPage(text:string,page:number) {
  const parts:{page:number;text:string}[]=[]
  for (let start=0;start<text.length;){
    let end=Math.min(text.length,start+420)
    if(end<text.length){
      const boundary=text.lastIndexOf(' ',end)
      if(boundary>start+300) end=boundary
    }
    parts.push({page,text:text.slice(start,end).trim()})
    if(end===text.length) break
    start=end-65
  }
  return parts
}
