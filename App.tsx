import React, { useEffect, useState, useContext, useRef } from 'react';
import { HashRouter, Routes, Route, Navigate } from 'react-router-dom';
import firebase from 'firebase/compat/app';
import { auth, db } from './services/firebase';
import Login from './pages/Login';
import Feed from './pages/Feed';
import Profile from './pages/Profile';
import CreatePost from './pages/CreatePost';
import Settings from './pages/Settings';
import Search from './pages/Search';
import Notifications from './pages/Notifications';
import PublicGuestPost from './pages/PublicGuestPost';
import Inbox from './pages/Inbox'; 
import ChatDetail from './pages/ChatDetail'; 
import AdminDashboard from './pages/AdminDashboard';
import { Navbar } from './components/Navbar';
import { LoadingSpinner } from './components/UI';
import { BadgeCheck, X } from 'lucide-react';

// Context to share App State (User & Demo Mode)
export const AppStateContext = React.createContext<{
  user: firebase.User | any | null;
  isDemo: boolean;
  darkMode: boolean;
  setDemoMode: (value: boolean) => void;
  toggleDarkMode: () => void;
}>({ 
  user: null, 
  isDemo: false, 
  darkMode: false,
  setDemoMode: () => {},
  toggleDarkMode: () => {}
});

export const useAppState = () => useContext(AppStateContext);

const DEMO_USER = {
  uid: 'demo-user-123',
  displayName: 'زائر تجريبي',
  username: 'demo_user',
  photoURL: 'https://ui-avatars.com/api/?name=Demo+User&background=FFD93D&color=000',
  email: 'demo@secrettoon.app',
  isAnonymous: true
};

const App: React.FC = () => {
  const [user, setUser] = useState<firebase.User | any | null>(null);
  const [loading, setLoading] = useState(true);
  const [isDemo, setIsDemo] = useState(false);
  const [darkMode, setDarkMode] = useState(() => {
    return localStorage.getItem('theme') === 'dark';
  });

  // State for Verification Popup
  const [showVerifiedPopup, setShowVerifiedPopup] = useState(false);
  const previousVerifiedState = useRef<boolean | null>(null);

  useEffect(() => {
    const unsubscribe = auth.onAuthStateChanged((currentUser) => {
      if (!isDemo) {
        setUser(currentUser);
        setLoading(false);
      }
    });
    return () => unsubscribe();
  }, [isDemo]);

  // Real-time listener for current user's profile changes (Verification Logic)
  useEffect(() => {
    if (!user || isDemo) return;

    const userUnsub = db.collection('users').doc(user.uid).onSnapshot((doc) => {
        if (doc.exists) {
            const data = doc.data();
            const isVerified = data?.isVerified === true;

            // Check if status changed from false -> true
            if (previousVerifiedState.current === false && isVerified === true) {
                setShowVerifiedPopup(true);
                // Play a success sound if desired
                const audio = new Audio('https://assets.mixkit.co/active_storage/sfx/2000/2000-preview.mp3');
                audio.volume = 0.5;
                audio.play().catch(() => {});
            }

            previousVerifiedState.current = isVerified;
        }
    }, (error) => console.warn("User listener error", error));

    return () => userUnsub();
  }, [user, isDemo]);

  // When Demo Mode is toggled
  useEffect(() => {
    if (isDemo) {
      setUser(DEMO_USER);
      setLoading(false);
    } else {
      if (auth.currentUser) {
        setUser(auth.currentUser);
      } else {
        setUser(null);
      }
    }
  }, [isDemo]);

  // Handle Dark Mode
  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
      localStorage.setItem('theme', 'dark');
    } else {
      document.documentElement.classList.remove('dark');
      localStorage.setItem('theme', 'light');
    }
  }, [darkMode]);

  const toggleDarkMode = () => setDarkMode(!darkMode);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-100 dark:bg-gray-900">
        <LoadingSpinner />
      </div>
    );
  }

  return (
    <AppStateContext.Provider value={{ user, isDemo, darkMode, setDemoMode: setIsDemo, toggleDarkMode }}>
      <HashRouter>
        <div className="min-h-screen font-sans text-gray-900 selection:bg-toon-yellow selection:text-black dark:text-gray-100 transition-colors">
          <Routes>
            <Route path="/" element={user ? <Feed /> : <Navigate to="/login" />} />
            <Route path="/create" element={user ? <CreatePost /> : <Navigate to="/login" />} />
            <Route path="/profile" element={user ? <Profile /> : <Navigate to="/login" />} />
            <Route path="/user/:userId" element={user ? <Profile /> : <Navigate to="/login" />} />
            
            <Route path="/notifications" element={user ? <Notifications /> : <Navigate to="/login" />} />
            <Route path="/u/:userId" element={<PublicGuestPost />} />
            
            <Route path="/search" element={user ? <Search /> : <Navigate to="/login" />} />
            <Route path="/settings" element={user ? <Settings /> : <Navigate to="/login" />} />
            <Route path="/admin" element={user ? <AdminDashboard /> : <Navigate to="/login" />} />
            
            <Route path="/inbox" element={user ? <Inbox /> : <Navigate to="/login" />} />
            <Route path="/chat/:chatId" element={user ? <ChatDetail /> : <Navigate to="/login" />} />
            
            <Route path="/login" element={!user ? <Login /> : <Navigate to="/" />} />
          </Routes>
          
          {user && <Navbar user={user} />}

          {/* Verification Success Popup */}
          {showVerifiedPopup && (
             <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm animate-[fadeIn_0.3s_ease-out]">
                 <div className="bg-white dark:bg-gray-800 rounded-2xl border-4 border-toon-blue p-8 max-w-sm w-full text-center relative shadow-[0_0_50px_rgba(59,130,246,0.5)] animate-[bounceIn_0.5s_cubic-bezier(0.175,0.885,0.32,1.275)]">
                     <button 
                        onClick={() => setShowVerifiedPopup(false)}
                        className="absolute top-2 right-2 text-gray-400 hover:text-gray-600"
                     >
                         <X size={24} />
                     </button>
                     
                     <div className="w-24 h-24 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-4 border-4 border-toon-blue">
                         <BadgeCheck size={64} className="text-toon-blue" />
                     </div>
                     
                     <h2 className="text-2xl font-black text-gray-900 dark:text-white mb-2">مبروك! 🎉</h2>
                     <p className="text-gray-600 dark:text-gray-300 font-bold text-lg leading-relaxed">
                         تم توثيق حسابك بنجاح!
                         <br/>
                         لديك الآن الشارة الزرقاء المميزة.
                     </p>
                     
                     <button 
                        onClick={() => setShowVerifiedPopup(false)}
                        className="mt-6 w-full bg-toon-blue text-white font-bold py-3 rounded-xl border-2 border-black shadow-hard hover:translate-y-1 hover:shadow-none transition-all"
                     >
                         شكراً!
                     </button>
                 </div>
             </div>
          )}

        </div>
      </HashRouter>
    </AppStateContext.Provider>
  );
};

export default App;