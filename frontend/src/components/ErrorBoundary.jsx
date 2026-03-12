import React from 'react'

export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error }
  }

  componentDidCatch(error, errorInfo) {
    console.error('Error caught by boundary:', error, errorInfo)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          width: '100%',
          height: '100%',
          backgroundColor: '#f5f5f5',
          color: '#333',
          fontSize: '14px',
          padding: '20px',
          textAlign: 'center',
          borderRadius: '8px',
          border: '1px solid #ddd'
        }}>
          <div>
            <p style={{ marginBottom: '10px', fontWeight: 'bold' }}>⚠️ Component Error</p>
            <p style={{ marginBottom: '10px', fontSize: '12px', color: '#666' }}>
              Something went wrong with the 3D viewer.
            </p>
            <details style={{ textAlign: 'left', fontSize: '11px', color: '#999', marginTop: '10px' }}>
              <summary style={{ cursor: 'pointer' }}>Details</summary>
              <pre style={{ 
                backgroundColor: '#f0f0f0', 
                padding: '10px', 
                borderRadius: '4px',
                overflow: 'auto',
                maxHeight: '100px'
              }}>
                {this.state.error?.toString()}
              </pre>
            </details>
          </div>
        </div>
      )
    }

    return this.props.children
  }
}
