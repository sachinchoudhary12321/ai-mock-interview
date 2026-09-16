import { HashRouter, Routes, Route } from "react-router-dom";
import Upload from "./pages/Upload.jsx";
import Interview from "./pages/Interview.jsx";
import Dashboard from "./pages/Dashboard.jsx";

export default function App() {
  return (
    <HashRouter>
      <Routes>
        <Route path="/" element={<Upload />} />
        <Route path="/interview/:interviewId" element={<Interview />} />
        <Route path="/report/:interviewId" element={<Dashboard />} />
      </Routes>
    </HashRouter>
  );
}
