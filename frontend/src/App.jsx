import { useState, useEffect } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import './styles/App.css'
import FrontPage from './pages/FrontPage'
import LandingPage from './pages/LandingPage'
import DesignPage from './pages/DesignPage'
import SiteAnalyticsPage from './pages/site_analytics'

const PROJECT_DATA_STORAGE_KEY = 'terraai_projectData_v1'

function App() {
  const navigate = useNavigate()
  const location = useLocation()
  const [projectData, setProjectData] = useState(null)

  // Restore projectData for this tab on initial load
  useEffect(() => {
    try {
      if (typeof window !== 'undefined') {
        const stored = window.sessionStorage.getItem(PROJECT_DATA_STORAGE_KEY)
        if (stored) {
          const parsed = JSON.parse(stored)
          setProjectData(parsed)
        }
      }
    } catch (err) {
      console.warn('Failed to restore projectData from sessionStorage:', err)
    }
  }, [])

  const handleGenerateDesign = (data) => {
    setProjectData(data)
    navigate('/designpage')
  }

  // Persist projectData per browser tab so project cards survive refresh
  useEffect(() => {
    try {
      if (typeof window !== 'undefined') {
        if (projectData) {
          window.sessionStorage.setItem(PROJECT_DATA_STORAGE_KEY, JSON.stringify(projectData))
        } else {
          window.sessionStorage.removeItem(PROJECT_DATA_STORAGE_KEY)
        }
      }
    } catch (err) {
      console.warn('Failed to persist projectData to sessionStorage:', err)
    }
  }, [projectData])

  const handleBackToLanding = () => {
    navigate('/landingpage')
  }

  const path = location.pathname
  return (
    <div className="app-container">
      {path === '/frontpage' ? (
        <FrontPage />
      ) : path === '/landingpage' ? (
        <LandingPage onGenerateDesign={handleGenerateDesign} projectData={projectData} />
      ) : path === '/designpage' ? (
        <DesignPage data={projectData} onBack={handleBackToLanding} />
      ) : path === '/site-analytics' ? (
        <SiteAnalyticsPage data={projectData} onBack={() => navigate('/designpage')} />
      ) : (
        <FrontPage />
      )}
    </div>
  )
}

export default App
