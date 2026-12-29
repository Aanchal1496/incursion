import '@fontsource-variable/inter'
import './style.css'
export const metadata = { title: 'Paardarshi · Procurement Explorer' }
export default function Root({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en-IN">
      <body>{children}</body>
    </html>
  )
}
