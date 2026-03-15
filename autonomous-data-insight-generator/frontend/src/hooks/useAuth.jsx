import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import axios from 'axios'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user,        setUser]        = useState(null)
  const [loading,     setLoading]     = useState(true)
  const [dataVersion, setDataVersion] = useState(0)

  const bumpData = useCallback(() => setDataVersion(v => v + 1), [])

  // restore session on mount
  useEffect(() => {
    const stored = localStorage.getItem('adig_token')
    const name   = localStorage.getItem('adig_name')
    const email  = localStorage.getItem('adig_email')
    if (stored) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${stored}`
      setUser({ token: stored, name, email })
    }
    setLoading(false)
  }, [])

  const login = async (email, password) => {
    const res = await axios.post('/api/auth/login', { email, password })
    _persist(res.data)
    return res.data
  }

  const signup = async (name, email, password) => {
    const res = await axios.post('/api/auth/signup', { name, email, password })
    _persist(res.data)
    return res.data
  }

  const logout = () => {
    localStorage.removeItem('adig_token')
    localStorage.removeItem('adig_name')
    localStorage.removeItem('adig_email')
    delete axios.defaults.headers.common['Authorization']
    setUser(null)
    setDataVersion(0)
  }

  const _persist = ({ token, name, email }) => {
    localStorage.setItem('adig_token', token)
    localStorage.setItem('adig_name',  name)
    localStorage.setItem('adig_email', email)
    axios.defaults.headers.common['Authorization'] = `Bearer ${token}`
    setUser({ token, name, email })
    setDataVersion(v => v + 1)  // trigger all data hooks to refetch
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, signup, logout, dataVersion, bumpData }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
