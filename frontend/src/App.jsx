import { Navigate, Route, Routes } from 'react-router-dom';
import { useAuth } from './lib/auth';
import Home from './pages/Home';
// M4 coordinator app
import CoordinatorLayout from './components/coordinator/CoordinatorLayout';
import CoordinatorLogin from './pages/coordinator/Login';
import Dashboard from './pages/coordinator/Dashboard';
import CaseDetail from './pages/coordinator/CaseDetail';
import Inventory from './pages/coordinator/Inventory';
import RoleRequests from './pages/coordinator/RoleRequests';
// M3 citizen app
import CitizenAuth from './pages/citizen/CitizenAuth';
import CitizenLayout from './components/citizen/CitizenLayout';
import Report from './pages/citizen/Report';
import MyCase from './pages/citizen/MyCase';
import MyCases from './pages/citizen/MyCases';
import Facilities from './pages/citizen/Facilities';
// Volunteer responder app
import VolunteerAuth from './pages/volunteer/VolunteerAuth';
import VolunteerLayout from './components/volunteer/VolunteerLayout';
import Assignments from './pages/volunteer/Assignments';
import AssignmentDetail from './pages/volunteer/AssignmentDetail';
import VolunteerProfile from './pages/volunteer/Profile';

const Guard = ({ children }) => {
  const { token, user } = useAuth();
  if (!token || (user?.role && user.role !== 'coordinator')) {
    return <Navigate to="/login" replace />;
  }
  return children;
};
const CitizenGuard = ({ children }) => (useAuth().token ? children : <Navigate to="/citizen/auth" replace />);
const VolunteerGuard = ({ children }) => {
  const { token, user } = useAuth();
  if (!token || (user?.role && user.role !== 'volunteer')) {
    return <Navigate to="/volunteer/auth" replace />;
  }
  return children;
};

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/login" element={<CoordinatorLogin />} />

      <Route path="/coordinator" element={<Guard><CoordinatorLayout /></Guard>}>
        <Route index element={<Dashboard />} />
        <Route path="cases/:id" element={<CaseDetail />} />
        <Route path="inventory" element={<Inventory />} />
        <Route path="role-requests" element={<RoleRequests />} />
      </Route>

      {/* Backwards-compatible shortcuts */}
      <Route path="/inventory" element={<Navigate to="/coordinator/inventory" replace />} />
      <Route path="/role-requests" element={<Navigate to="/coordinator/role-requests" replace />} />

      <Route path="/citizen/auth" element={<CitizenAuth />} />
      <Route path="/citizen" element={<CitizenGuard><CitizenLayout /></CitizenGuard>}>
        <Route index element={<Report />} />
        <Route path="cases" element={<MyCases />} />
        <Route path="case/:id" element={<MyCase />} />
        <Route path="facilities" element={<Facilities />} />
      </Route>

      <Route path="/volunteer/auth" element={<VolunteerAuth />} />
      <Route path="/volunteer" element={<VolunteerGuard><VolunteerLayout /></VolunteerGuard>}>
        <Route index element={<Assignments />} />
        <Route path="assignment/:id" element={<AssignmentDetail />} />
        <Route path="profile" element={<VolunteerProfile />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
