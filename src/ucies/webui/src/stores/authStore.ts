import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { apiClient } from '../lib/api'

export interface AuthState {
  isAuthenticated: boolean
  callerIdentity: string | null
  authority: string | null
  token: string | null
  login: (callerIdentity: string, authority: string) => Promise<void>
  logout: () => void
  checkAuth: () => Promise<void>
}

type AuthStoreSet = (partial: Partial<AuthState> | ((state: AuthState) => Partial<AuthState>)) => void
type AuthStoreGet = () => AuthState

export const useAuthStore = create<AuthState>()(
  persist(
    (set: AuthStoreSet, get: AuthStoreGet) => ({
      isAuthenticated: false,
      callerIdentity: null,
      authority: null,
      token: null,

      login: async (callerIdentity: string, authority: string) => {
        try {
          const response = await apiClient.post('/auth/verify', { callerIdentity, authority })
          const { token } = response.data

          apiClient.defaults.headers.common['Authorization'] = `Bearer ${token}`
          apiClient.defaults.headers.common['X-Caller-Identity'] = callerIdentity

          set({
            isAuthenticated: true,
            callerIdentity,
            authority,
            token,
          })
        } catch (error) {
          throw new Error('Invalid credentials or API unavailable')
        }
      },

      logout: () => {
        delete apiClient.defaults.headers.common['Authorization']
        delete apiClient.defaults.headers.common['X-Caller-Identity']
        set({
          isAuthenticated: false,
          callerIdentity: null,
          authority: null,
          token: null,
        })
      },

      checkAuth: async () => {
        const { token, callerIdentity, authority } = get()
        if (!token || !callerIdentity || !authority) {
          set({ isAuthenticated: false })
          return
        }

        try {
          apiClient.defaults.headers.common['Authorization'] = `Bearer ${token}`
          apiClient.defaults.headers.common['X-Caller-Identity'] = callerIdentity
          await apiClient.get('/health')
          set({ isAuthenticated: true })
        } catch {
          get().logout()
        }
      },
    }),
    {
      name: 'ucies-auth',
      partialize: (state: AuthState) => ({
        callerIdentity: state.callerIdentity,
        authority: state.authority,
        token: state.token,
      }),
    }
  )
)