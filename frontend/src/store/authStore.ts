import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import axios from 'axios'
import type { User, UserRole } from '../types'

interface AuthState {
  user: User | null
  accessToken: string | null
  refreshToken: string | null
  loading: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  refreshAccessToken: () => Promise<void>
  setUser: (user: User) => void
  hasRole: (roles: UserRole[]) => boolean
}

const api = axios.create({
  baseURL: '/api/v1',
})

api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      accessToken: null,
      refreshToken: null,
      loading: true,

      login: async (username: string, password: string) => {
        const response = await api.post('/auth/login', { username, password })
        const { access_token, refresh_token } = response.data
        set({ accessToken: access_token, refreshToken: refresh_token })

        // Fetch user profile
        const userResponse = await api.get('/auth/me')
        set({ user: userResponse.data, loading: false })
      },

      logout: () => {
        set({ user: null, accessToken: null, refreshToken: null })
      },

      refreshAccessToken: async () => {
        const refreshToken = get().refreshToken
        if (!refreshToken) throw new Error('No refresh token')

        const response = await api.post('/auth/refresh', { refresh_token: refreshToken })
        const { access_token, refresh_token } = response.data
        set({ accessToken: access_token, refreshToken: refresh_token })
      },

      setUser: (user: User) => set({ user, loading: false }),

      hasRole: (roles: UserRole[]) => {
        const user = get().user
        return user ? roles.includes(user.role) : false
      },
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        user: state.user,
      }),
      onRehydrateStorage: () => (state) => {
        if (state) {
          state.loading = false
        }
      },
    }
  )
)