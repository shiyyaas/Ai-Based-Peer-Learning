import { createRoot } from 'react-dom/client'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { PublicLayout, Workspace } from './layouts'
import { Feedback, Scroll, Go } from './ui'
import { Auth, Landing, Legal } from './pages/Public'
import { Dashboard, FindPeers, PeerProfile, Requests, Messages } from './pages/Peers'
import { Onboarding, MyProfile, Settings } from './pages/Profile'
import { Discovery, Qualifications, Institution, Programme, Saved } from './pages/Education'
import { AdminDashboard, Catalogue, Editor, Moderation } from './pages/Admin'
import './theme.css'
createRoot(document.getElementById('root')!).render(
  <BrowserRouter>
    <Scroll />
    <Feedback />
    <Routes>
      <Route element={<PublicLayout />}>
        <Route index element={<Landing />} />
        <Route path="login" element={<Auth key="login" mode="login" />} />
        <Route path="register" element={<Auth key="register" mode="register" />} />
        <Route path="recover" element={<Auth key="recover" mode="recover" />} />
        <Route path="privacy" element={<Legal />} />
      </Route>
      <Route path="app" element={<Workspace />}>
        <Route index element={<Dashboard />} />
        <Route path="onboarding" element={<Onboarding />} />
        <Route path="profile" element={<MyProfile />} />
        <Route path="peers" element={<FindPeers />} />
        <Route path="peers/:id" element={<PeerProfile />} />
        <Route path="requests" element={<Requests />} />
        <Route path="messages" element={<Messages />} />
        <Route path="settings" element={<Settings />} />
        <Route path="education" element={<Discovery />} />
        <Route path="education/preferences" element={<Qualifications />} />
        <Route path="education/institutions/:id" element={<Institution />} />
        <Route path="education/programmes/:id" element={<Programme />} />
        <Route path="education/saved" element={<Saved />} />
      </Route>
      <Route path="admin" element={<Workspace admin />}>
        <Route index element={<AdminDashboard />} />
        <Route path="catalogue" element={<Catalogue />} />
        <Route path="catalogue/:id" element={<Editor />} />
        <Route path="reports" element={<Moderation />} />
      </Route>
      <Route
        path="*"
        element={
          <main className="panel max-w-lg mx-auto my-8">
            <h1>Page unavailable</h1>
            <Go to="/">Return home</Go>
          </main>
        }
      />
    </Routes>
  </BrowserRouter>,
)
