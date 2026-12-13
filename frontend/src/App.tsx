import { Link, Route, Routes } from 'react-router'
import PlayPage from './pages/PlayPage'
import AdminPage from './pages/AdminPage'
import LeaderboardPage from './pages/LeaderboardPage'
import SubmitPage from './pages/SubmitPage'
import UnlimitedPage from './pages/UnlimitedPage'

export default function App() {
  return (
    <>
      <nav className="flex gap-4 p-4 bg-green-800 text-white">
        <Link to="/">Play</Link>
        <Link to="/unlimited">Unlimited</Link>
        <Link to="/leaderboard">Leaderboard</Link>
        <Link to="/submit">Submit</Link>
        <Link to="/admin">Admin</Link>
      </nav>
      <main className="p-4">
        <Routes>
          <Route path="/" element={<PlayPage />} />
          <Route path="/admin" element={<AdminPage />} />
          <Route path="/leaderboard" element={<LeaderboardPage />} />
          <Route path="/submit" element={<SubmitPage />} />
          <Route path="/unlimited" element={<UnlimitedPage />} />
        </Routes>
      </main>
    </>
  )
}
