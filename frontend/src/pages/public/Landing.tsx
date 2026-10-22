import { Link } from 'react-router-dom';
import { Package, ArrowRight, MapPin, Bike, FileText, ShoppingBag, Smartphone, CheckCircle2, ShieldCheck, Zap, ShoppingCart } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { useAuth } from '@/hooks/useAuth';
import { dashboardForRole } from '@/components/auth/ProtectedRoute';

export function Landing() {
  const { user } = useAuth();
  const dashboardPath = user ? dashboardForRole(user.role) : null;

  return (
    <div className="min-h-screen bg-white dark:bg-zinc-950 flex flex-col font-sans overflow-x-hidden">
      
      {/* HEADER */}
      <header className="absolute top-0 left-0 right-0 z-50 px-6 py-4 flex items-center justify-between max-w-7xl mx-auto w-full">
        <div className="flex items-center gap-2 font-bold text-xl text-gray-900">
          <span className="inline-flex items-center justify-center w-10 h-10 bg-primary text-white rounded-lg shadow-md">
            <Package className="w-6 h-6" strokeWidth={2.5} />
          </span>
          <div className="leading-tight">
            Delivery App
            <span className="block text-[10px] uppercase tracking-widest text-gray-500 font-semibold">Fast • Safe • Reliable</span>
          </div>
        </div>
        
        <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-gray-700">
          <Link to="/" className="text-primary border-b-2 border-primary pb-1">Home</Link>
          <a href="#features" className="hover:text-primary transition-colors">About</a>
          <a href="#features" className="hover:text-primary transition-colors">Services</a>
          <a href="#how-it-works" className="hover:text-primary transition-colors">How It Works</a>
          <Link to="/help" className="hover:text-primary transition-colors">Contact</Link>
        </nav>

        <div className="flex items-center gap-2 sm:gap-3">
          {dashboardPath ? (
            <Link to={dashboardPath}>
              <Button size="sm" className="shadow-lg">Go to Dashboard</Button>
            </Link>
          ) : (
            <>
              <Link to="/login?role=buyer">
                <Button variant="outline" size="sm" className="hidden lg:inline-flex bg-white/80 backdrop-blur-sm border-gray-300">Customer Login</Button>
              </Link>              
              <Link to="/login?role=rider">
                <Button variant="outline" size="sm" className="hidden lg:inline-flex bg-white/80 backdrop-blur-sm border-gray-300">Rider Login</Button>
              </Link>              
              <Link to="/help">
                <Button size="sm" className="shadow-lg">Help</Button>
              </Link>
            </>
          )} 
        </div>
      </header>

      {/* HERO SECTION */}
      <section className="relative w-full h-150 md:h-175  flex items-center pt-20">
        <div className="absolute inset-0 z-0">
          <div className="absolute inset-0 bg-linear-to-r from-white via-white/90 to-transparent z-10 w-full md:w-3/4" />
          <img 
            src="/images/hero-bajaj.png" 
            alt="Delivery Rider" 
            className="w-full h-full object-cover object-[center_right]"
            onError={(e) => {
              (e.target as HTMLImageElement).src = 'https://images.unsplash.com/photo-1558981403-c5f9899a28bc?q=80&w=2000&auto=format&fit=crop';
            }}
          />
        </div>

        <div className="relative z-20 max-w-7xl mx-auto px-6 w-full mt-10">
          <div className="max-w-2xl bg-white/60 md:bg-transparent backdrop-blur-md md:backdrop-blur-none p-6 md:p-0 rounded-2xl">
            <h1 className="text-4xl md:text-5xl lg:text-7xl font-extrabold text-gray-900 leading-[1.1] mb-6">
              Your Trusted <br />
              <span className="text-primary">Delivery Partner</span> <br />
              Anywhere You Are
            </h1>
            <p className="text-lg md:text-xl text-gray-700 mb-8 max-w-lg font-medium">
              From documents to parcels, we get it to you fast, safe and reliable. Right to your doorstep.
            </p>
            
            <div className="flex flex-col sm:flex-row gap-4 mb-8">
              <Link to="/signup?role=buyer">
                <Button size="lg" className="w-full sm:w-auto shadow-xl shadow-primary/30 h-14 px-8 text-lg rounded-xl">
                  <Package className="w-5 h-5 mr-2" />
                  Request a Delivery
                  <ArrowRight className="w-5 h-5 ml-2" />
                </Button>
              </Link>
              <Link to="/signup?role=rider">
                <Button variant="outline" size="lg" className="w-full sm:w-auto h-14 px-8 text-lg rounded-xl bg-white/90">
                  <Smartphone className="w-5 h-5 mr-2" />
                  Become a Rider
                </Button>
              </Link>
            </div>

            <div className="flex flex-wrap items-center gap-6 text-sm font-semibold text-gray-800">
              <div className="flex items-center gap-2"><MapPin className="w-5 h-5 text-primary" /> All Areas Covered</div>
              <div className="flex items-center gap-2"><ShieldCheck className="w-5 h-5 text-primary" /> Safe & Reliable</div>
              <div className="flex items-center gap-2"><Zap className="w-5 h-5 text-primary" /> Fast Delivery</div>
            </div>
          </div>
        </div>
      </section>

      {/* FEATURES STRIP */}
      <section id="features" className="bg-white dark:bg-zinc-950 py-12 border-b border-gray-100 dark:border-zinc-900">
        <div className="max-w-7xl mx-auto px-6">
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-6 md:gap-4">
            <FeatureItem icon={<FileText />} title="Documents" color="bg-primary" />
            <FeatureItem icon={<Package />} title="Parcels" color="bg-amber-500" />
            <FeatureItem icon={<ShoppingBag />} title="Shop-to-Door" color="bg-blue-500" />
            <FeatureItem icon={<ShoppingCart />} title="E-commerce" color="bg-purple-500" />
            <FeatureItem icon={<MapPin />} title="Intercity" color="bg-red-500" />
          </div>
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section id="how-it-works" className="bg-gray-50 dark:bg-zinc-900/30 py-20">
        <div className="max-w-7xl mx-auto px-6">
          <div className="mb-12">
            <h2 className="text-3xl md:text-4xl font-extrabold text-gray-900 dark:text-gray-50 mb-4">How It Works</h2>
            <p className="text-gray-600 dark:text-gray-400 text-lg">Getting your delivery is simple and easy.</p>
            <p className="text-primary font-medium mt-2 italic">Moving You Forward</p>
          </div>

          <div className="grid md:grid-cols-4 gap-8 relative">
            <div className="hidden md:block absolute top-10 left-[10%] right-[10%] h-0.5 bg-gray-200 dark:bg-zinc-800 z-0" />
            <StepItem number="1" icon={<Smartphone />} title="Place Your Order" desc="Use our app or website to request a delivery." />
            <StepItem number="2" icon={<Bike />} title="We Assign a Rider" desc="A nearby rider picks up your request." />
            <StepItem number="3" icon={<MapPin />} title="Track in Real-Time" desc="Follow your delivery on the map." />
            <StepItem number="4" icon={<CheckCircle2 />} title="Get It Delivered" desc="Receive your item safely and on time." />
          </div>
        </div>
      </section>

      <footer className="py-8 text-center text-sm text-gray-500 border-t border-gray-100 dark:border-zinc-900">
        <p>© {new Date().getFullYear()} Delivery App. All rights reserved.</p>
      </footer>
    </div>
  );
}

function FeatureItem({ icon, title, color }: { icon: React.ReactNode, title: string, color: string }) {
  return (
    <div className="flex flex-col md:flex-row items-center md:items-start gap-3 text-center md:text-left">
      <div className={`w-12 h-12 rounded-full ${color} text-white flex items-center justify-center shrink-0 shadow-md`}>
        {icon}
      </div>
      <div>
        <h3 className="font-bold text-gray-900 dark:text-gray-100">{title}</h3>
        <p className="text-xs text-gray-500 mt-1 hidden md:block">Reliable & Fast</p>
      </div>
    </div>
  );
}

function StepItem({ number, icon, title, desc }: { number: string, icon: React.ReactNode, title: string, desc: string }) {
  return (
    <div className="relative z-10 flex flex-col items-center text-center">
      <div className="w-20 h-20 bg-white dark:bg-zinc-800 rounded-full shadow-lg border border-gray-100 dark:border-zinc-700 flex items-center justify-center text-primary mb-6 relative">
        {icon}
        <div className="absolute -top-1 -right-1 w-7 h-7 bg-primary text-white text-sm font-bold rounded-full flex items-center justify-center border-2 border-white dark:border-zinc-900">
          {number}
        </div>
      </div>
      <h3 className="font-bold text-lg text-gray-900 dark:text-gray-100 mb-2">{title}</h3>
      <p className="text-sm text-gray-500 dark:text-gray-400 max-w-50">{desc}</p>
    </div>
  );
}