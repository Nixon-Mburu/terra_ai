import { useNavigate } from 'react-router-dom'
import '../styles/frontpage/index.css'
import logo from '../assets/logo.png'
import HeroSection from '../components/HeroSection'

export default function FrontPage() {
  const navigate = useNavigate()

  const handleStartBuilding = () => {
    navigate('/landingpage')
  }

  return (
    <>
      {/* Header with Logo */}
      <header className="frontpage-header">
        <div className="frontpage-header-logo">
          <img src={logo} alt="TerraAI Logo" className="logo-image" />
          <h1 className="logo-text">TerraAI</h1>
        </div>
      </header>

      {/* Main Container */}
      <div className="frontpage-container">
        {/* Background Blobs */}
        <div className="frontpage-bg">
          <div className="blob blob-1"></div>
          <div className="blob blob-2"></div>
          <div className="blob blob-3"></div>
        </div>

        {/* Hero Section */}
        <HeroSection />
      </div>
    </>
  )
}
