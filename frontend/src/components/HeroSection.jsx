import React from 'react'
import { useNavigate } from 'react-router-dom'
import heroImage from '../assets/hero_image.png'
import MetricsContainer from './MetricsContainer'

export default function HeroSection() {
  const navigate = useNavigate()

  const handleStartBuilding = () => {
    navigate('/landingpage')
  }

  return (
    <section className="hero-section">
      {/* Tagline & Subtagline */}
      <div className="hero-tagline-wrapper">
        <h1 className="hero-tagline">
          Helping you <span className="highlight-yellow">find</span> where to <span className="highlight-yellow">build Anything</span>
        </h1>
        <p className="hero-subtagline">
          An intelligent site selection engine using data and satellite imagery
        </p>
      </div>

      {/* CTA Button */}
      <div className="hero-cta-wrapper">
        <button className="hero-cta-button" onClick={handleStartBuilding}>
          Start Building
        </button>
      </div>

      {/* Hero Image */}
      <div className="hero-image-container">
        <img src={heroImage} alt="Hero" className="hero-image" />
        <MetricsContainer />
      </div>
    </section>
  )
}
