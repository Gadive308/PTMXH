import { ArrowUpRight } from 'lucide-react'
import { BrandMark } from '../../components/ui/BrandMark'

const suggestions = [
  'Ai sáng lập VinFast?',
  'Ai sáng lập BHD?',
  'Alain Kittler có mối liên hệ gì với The Society Management?',
]

export function WelcomeScreen({
  onSuggestion,
}: {
  onSuggestion: (question: string) => void
}) {
  return (
    <div className="welcome-content">
      <div className="welcome-mark">
        <BrandMark size={56} />
      </div>

      <h1>VN BizGraph</h1>

      <p className="welcome-description">
        Khám phá tri thức từ mạng lưới doanh nghiệp Việt Nam.
      </p>

      <div className="suggestions">
        {suggestions.map((question) => (
          <button
            className="suggestion"
            key={question}
            type="button"
            onClick={() => onSuggestion(question)}
          >
            <span>{question}</span>
            <ArrowUpRight size={15} />
          </button>
        ))}
      </div>
    </div>
  )
}