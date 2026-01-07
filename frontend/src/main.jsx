import React from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom'
import Student from './student.jsx'
import Teacher from './teacher.jsx'

function App() {
  return (
    <BrowserRouter>
      <nav style={{ padding: 12, borderBottom: '1px solid #ddd' }}>
        <Link to="/student" style={{ marginRight: 12 }}>Student</Link>
        <Link to="/teacher">Teacher</Link>
      </nav>
      <Routes>
        <Route path="/" element={<Student />} />
        <Route path="/student" element={<Student />} />
        <Route path="/teacher" element={<Teacher />} />
      </Routes>
    </BrowserRouter>
  )
}

createRoot(document.getElementById('root')).render(<App />)
