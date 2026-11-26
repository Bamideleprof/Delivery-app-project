// src/pages/public/Landing.tsx
import { Link } from 'react-router-dom';
import { toast } from 'sonner';
import { 
  Package, ArrowRight, MapPin, Bike, FileText, ShoppingBag, 
  Smartphone, CheckCircle2, ShieldCheck, Zap, ShoppingCart,
  Mail, Phone, MessageCircle, Send, TrendingUp, Users
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { useAuth } from '@/hooks/useAuth';
import { dashboardForRole } from '@/components/auth/ProtectedRoute';

export function Landing() {
  const { user } = useAuth();
  const dashboardPath = user ? dashboardForRole(user.role) : null;

  return (
    // Added scroll-smooth for the anchor links
    <div className="min-h-screen bg-white dark:bg-zinc-950 flex flex-col font-sans overflow-x-hidden scroll-smooth">
      
      {/* HEADER - Changed to sticky with backdrop blur for better scrolling */}
      <header className="sticky top-0 left-0 right-0 z-50 px-6 py-4 flex items-center justify-between bg-white/80 dark:bg-zinc-950/80 backdrop-blur-md border-b border-gray-100 dark:border-zinc-900">
        <div className="max-w-7xl mx-auto w-full flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2 font-bold text-xl text-gray-900 dark:text-white">
            <span className="inline-flex items-center justify-center w-10 h-10 bg-primary text-white rounded-lg shadow-md">
              <Package className="w-6 h-6" strokeWidth={2.5} />
            </span>
            <div className="leading-tight">
              Delivery App
              <span className="block text-[10px] uppercase tracking-widest text-gray-500 font-semibold">Fast • Safe • Reliable</span>
            </div>
          </Link>
          
          <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-gray-700 dark:text-gray-300">
            <a href="#home" className="text-primary border-b-2 border-primary pb-1">Home</a>
            <a href="#about" className="hover:text-primary transition-colors">About</a>
            <a href="#services" className="hover:text-primary transition-colors">Services</a>
            <a href="#how-it-works" className="hover:text-primary transition-colors">How It Works</a>
            <a href="#contact" className="hover:text-primary transition-colors">Contact</a>
          </nav>

          <div className="flex items-center gap-2 sm:gap-3">
            {dashboardPath ? (
              <Link to={dashboardPath}>
                <Button size="sm" className="shadow-lg">Go to Dashboard</Button>
              </Link>
            ) : (
              <>
                <Link to="/login?role=buyer" className="hidden lg:block">
                  <Button variant="outline" size="sm" className="bg-white/80 dark:bg-zinc-900/80">Customer Login</Button>
                </Link>              
                <Link to="/login?role=rider" className="hidden lg:block">
                  <Button variant="outline" size="sm" className="bg-white/80 dark:bg-zinc-900/80">Rider Login</Button>
                </Link>

                {/* ✅ MOBILE: Show a single "Log In" button */}
                <Link to="/login" className="block lg:hidden">
                  <Button variant="outline" size="sm" className="bg-white/80 dark:bg-zinc-900/80">Log In</Button>
                </Link>
                 {/* Sign Up (Visible on all screens) */}        
                <Link to="/signup">
                  <Button size="sm" className="shadow-lg">Sign Up</Button>
                </Link>
              </>
            )} 
          </div>
        </div>
      </header>

      {/* HERO SECTION */}
      <section id="home" className="relative w-full h-150 md:h-175 flex items-center">
        <div className="absolute inset-0 z-0">
          <div className="absolute inset-0 bg-linear-to-r from-white via-white/90 to-transparent dark:from-zinc-950 dark:via-zinc-950/90 z-10 w-full md:w-3/4" />
          <img 
            src="/images/hero-rider.webp" // Make sure this matches your image name!
            alt="Delivery Rider" 
            fetchPriority="high"
            decoding="async"
            className="w-full h-full object-cover object-[center_right]"
            // onError={(e) => {
            //   (e.target as HTMLImageElement).src = 'https://images.unsplash.com/photo-1558981403-c5f9899a28bc?q=80&w=2000&auto=format&fit=crop';
            // }}
          />
        </div>

        <div className="relative z-20 max-w-7xl mx-auto px-6 w-full mt-10">
          <div className="max-w-2xl bg-white/60 md:bg-transparent backdrop-blur-md md:backdrop-blur-none p-6 md:p-0 rounded-2xl dark:bg-zinc-900/60 md:dark:bg-transparent">
            <h1 className="text-4xl md:text-5xl lg:text-7xl font-extrabold text-gray-900 dark:text-white leading-[1.1] mb-6">
              Your Trusted <br />
              <span className="text-primary">Delivery Partner</span> <br />
              Anywhere You Are
            </h1>
            <p className="text-lg md:text-xl text-gray-700 dark:text-gray-300 mb-8 max-w-lg font-medium">
              From documents to parcels, we get it to you fast, safe and reliable. Right to your doorstep.
            </p>
            
            <div className="flex flex-col sm:flex-row gap-4 mb-8">
              <Link to="/signup?role=buyer">
                <Button size="lg" className="w-full sm:w-auto shadow-xl shadow-primary/30 h-14 px-8 text-lg rounded-xl">
                  <Package className="w-5 h-5 mr-2" /> Request a Delivery <ArrowRight className="w-5 h-5 ml-2" />
                </Button>
              </Link>
              <Link to="/signup?role=rider">
                <Button variant="outline" size="lg" className="w-full sm:w-auto h-14 px-8 text-lg rounded-xl bg-white/90 dark:bg-zinc-900/90">
                  <Smartphone className="w-5 h-5 mr-2" /> Become a Rider
                </Button>
              </Link>
            </div>

            <div className="flex flex-wrap items-center gap-6 text-sm font-semibold text-gray-800 dark:text-gray-200">
              <div className="flex items-center gap-2"><MapPin className="w-5 h-5 text-primary" /> All Areas Covered</div>
              <div className="flex items-center gap-2"><ShieldCheck className="w-5 h-5 text-primary" /> Safe & Reliable</div>
              <div className="flex items-center gap-2"><Zap className="w-5 h-5 text-primary" /> Fast Delivery</div>
            </div>
          </div>
        </div>
      </section>

      {/* ABOUT SECTION */}
      <section id="about" className="py-20 bg-white dark:bg-zinc-950">
        <div className="max-w-7xl mx-auto px-6">
          <div className="grid md:grid-cols-2 gap-12 items-center">
            <div>
              <h2 className="text-3xl md:text-4xl font-extrabold text-gray-900 dark:text-white mb-6">Redefining Urban Logistics</h2>
              <p className="text-lg text-gray-600 dark:text-gray-400 mb-6 leading-relaxed">
                We are more than just a delivery app. We are your logistics partner. Our mission is to simplify how people and businesses move things across the city through technology, speed, and trust.
              </p>
              <p className="text-lg text-gray-600 dark:text-gray-400 mb-8 leading-relaxed">
                Whether it's an urgent document, a forgotten item, or your weekly e-commerce orders, our network of verified riders is always ready to get it there safely.
              </p>
              <div className="flex gap-6">
                <div>
                  <p className="text-4xl font-extrabold text-primary flex items-center gap-2"><TrendingUp className="w-8 h-8" /> 10k+</p>
                  <p className="text-sm text-gray-500 font-medium mt-1">Deliveries Completed</p>
                </div>
                <div>
                  <p className="text-4xl font-extrabold text-primary flex items-center gap-2"><Users className="w-8 h-8" /> 500+</p>
                  <p className="text-sm text-gray-500 font-medium mt-1">Verified Riders</p>
                </div>
              </div>
            </div>
            <div className="bg-primary/5 dark:bg-primary/10 rounded-3xl p-8 border border-primary/10">
              <h3 className="text-xl font-bold mb-6 text-gray-900 dark:text-white">Why Choose Us?</h3>
              <ul className="space-y-4">
                <li className="flex items-start gap-3">
                  <CheckCircle2 className="w-6 h-6 text-green-500 shrink-0" />
                  <div>
                    <h4 className="font-semibold text-gray-900 dark:text-white">Verified & Safe</h4>
                    <p className="text-sm text-gray-500">All riders undergo rigorous KYC and background checks.</p>
                  </div>
                </li>
                <li className="flex items-start gap-3">
                  <CheckCircle2 className="w-6 h-6 text-green-500 shrink-0" />
                  <div>
                    <h4 className="font-semibold text-gray-900 dark:text-white">Real-Time Tracking</h4>
                    <p className="text-sm text-gray-500">Watch your package move on the map in real-time.</p>
                  </div>
                </li>
                <li className="flex items-start gap-3">
                  <CheckCircle2 className="w-6 h-6 text-green-500 shrink-0" />
                  <div>
                    <h4 className="font-semibold text-gray-900 dark:text-white">AI-Powered Support</h4>
                    <p className="text-sm text-gray-500">Get instant answers from our smart assistant, 24/7.</p>
                  </div>
                </li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* SERVICES SECTION */}
      <section id="services" className="py-20 bg-gray-50 dark:bg-zinc-900/30 border-y border-gray-100 dark:border-zinc-900">
        <div className="max-w-7xl mx-auto px-6">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-4xl font-extrabold text-gray-900 dark:text-white mb-4">Our Services</h2>
            <p className="text-lg text-gray-600 dark:text-gray-400 max-w-2xl mx-auto">Whatever you need to move, we have a service tailored for it. Fast, secure, and affordable.</p>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <ServiceCard 
              icon={<FileText />} 
              title="Documents" 
              desc="Fast and secure delivery for important letters, contracts, and documents." 
            />
            <ServiceCard 
              icon={<Package />} 
              title="Parcels" 
              desc="Send boxes and parcels across town with live tracking and proof of delivery." 
            />
            <ServiceCard 
              icon={<ShoppingBag />} 
              title="Shop-to-Door" 
              desc="We pick up from local stores and deliver straight to your doorstep." 
            />
            <ServiceCard 
              icon={<ShoppingCart />} 
              title="E-commerce" 
              desc="Reliable last-mile delivery for online businesses and marketplaces." 
            />
          </div>
        </div>
      </section>

      {/* HOW IT WORKS SECTION */}
      <section id="how-it-works" className="py-20 bg-white dark:bg-zinc-950">
        <div className="max-w-7xl mx-auto px-6">
          <div className="mb-12 text-center">
            <h2 className="text-3xl md:text-4xl font-extrabold text-gray-900 dark:text-white mb-4">How It Works</h2>
            <p className="text-gray-600 dark:text-gray-400 text-lg">Getting your delivery is simple and easy.</p>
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

      {/* CONTACT SECTION */}
      <section id="contact" className="py-20 bg-gray-50 dark:bg-zinc-900/30 border-t border-gray-100 dark:border-zinc-900">
        <div className="max-w-7xl mx-auto px-6">
          <div className="grid md:grid-cols-2 gap-12">
            <div>
              <h2 className="text-3xl md:text-4xl font-extrabold text-gray-900 dark:text-white mb-4">Need Help? Contact Us.</h2>
              <p className="text-lg text-gray-600 dark:text-gray-400 mb-8">
                Our support team is available to help with orders, payments, or rider inquiries. Reach out via any of these channels.
              </p>
              
              <div className="space-y-4">
                <a href="https://wa.me/2348114647989" target="_blank" rel="noreferrer" className="flex items-center gap-4 bg-white dark:bg-zinc-800 p-4 rounded-xl shadow-sm hover:shadow-md transition-shadow border border-gray-100 dark:border-zinc-700">
                  <div className="w-12 h-12 bg-green-100 text-green-600 rounded-full flex items-center justify-center">
                    <MessageCircle className="w-6 h-6" />
                  </div>
                  <div>
                    <h4 className="font-bold text-gray-900 dark:text-white">WhatsApp Support</h4>
                    <p className="text-sm text-gray-500">Chat with us instantly</p>
                  </div>
                </a>
                
                <a href="mailto:bamideleprof1@gmail.com" className="flex items-center gap-4 bg-white dark:bg-zinc-800 p-4 rounded-xl shadow-sm hover:shadow-md transition-shadow border border-gray-100 dark:border-zinc-700">
                  <div className="w-12 h-12 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center">
                    <Mail className="w-6 h-6" />
                  </div>
                  <div>
                    <h4 className="font-bold text-gray-900 dark:text-white">Email Us</h4>
                    <p className="text-sm text-gray-500">bamideleprof1@gmail.com</p>
                  </div>
                </a>

                <div className="flex items-center gap-4 bg-white dark:bg-zinc-800 p-4 rounded-xl shadow-sm border border-gray-100 dark:border-zinc-700">
                  <div className="w-12 h-12 bg-orange-100 text-primary rounded-full flex items-center justify-center">
                    <Phone className="w-6 h-6" />
                  </div>
                  <div>
                    <h4 className="font-bold text-gray-900 dark:text-white">Call Center</h4>
                    <p className="text-sm text-gray-500">+234 811 464 7989</p>
                  </div>
                </div>
              </div>
            </div>

            {/* Simple Contact Form */}
            <div className="bg-white dark:bg-zinc-900 p-8 rounded-2xl shadow-lg border border-gray-100 dark:border-zinc-800">
              <h3 className="text-xl font-bold mb-6 text-gray-900 dark:text-white">Send us a message</h3>
              <form className="space-y-4">
                <div>
                  <label className="block text-sm font-medium mb-1 text-gray-700 dark:text-gray-300">Name</label>
                  <input type="text" className="w-full px-4 py-2 rounded-lg border border-gray-300 dark:border-zinc-700 bg-transparent focus:ring-primary focus:border-primary outline-none" placeholder="Your Name" />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1 text-gray-700 dark:text-gray-300">Email</label>
                  <input type="email" className="w-full px-4 py-2 rounded-lg border border-gray-300 dark:border-zinc-700 bg-transparent focus:ring-primary focus:border-primary outline-none" placeholder="you@email.com" />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1 text-gray-700 dark:text-gray-300">Message</label>
                  <textarea rows={4} className="w-full px-4 py-2 rounded-lg border border-gray-300 dark:border-zinc-700 bg-transparent focus:ring-primary focus:border-primary outline-none resize-none" placeholder="How can we help?"></textarea>
                </div>
                <Button 
                  type="button" 
                  onClick={(e) => {
                    e.preventDefault();
                    toast.success("Message sent! We will contact you soon.");
                  }} 
                  className="w-full gap-2 h-12">
                  <Send className="w-4 h-4" /> Send Message
                </Button>
              </form>
            </div>
          </div>
        </div>
      </section>

      {/* MODERN FOOTER */}
      <footer className="bg-white dark:bg-zinc-950 pt-16 pb-8 border-t border-gray-100 dark:border-zinc-900">
        <div className="max-w-7xl mx-auto px-6 grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-8 mb-12">
          
          {/* Brand */}
          <div className="col-span-2 lg:col-span-1">
            <div className="flex items-center gap-2 font-bold text-xl text-gray-900 dark:text-white mb-4">
              <span className="inline-flex items-center justify-center w-8 h-8 bg-primary text-white rounded-lg">
                <Package className="w-5 h-5" />
              </span>
              Delivery App
            </div>
            <p className="text-sm text-gray-500 mb-4">
              Fast, safe, and reliable delivery across the city. Moving you forward.
            </p>
          </div>

          {/* Company */}
          <div>
            <h4 className="font-semibold text-gray-900 dark:text-white mb-4">Company</h4>
            <ul className="space-y-2 text-sm text-gray-500">
              <li><a href="#about" className="hover:text-primary transition-colors">About Us</a></li>
              <li><a href="#services" className="hover:text-primary transition-colors">Services</a></li>
              <li><a href="#how-it-works" className="hover:text-primary transition-colors">How It Works</a></li>
              <li><a href="#contact" className="hover:text-primary transition-colors">Contact</a></li>
            </ul>
          </div>

          {/* Support */}
          <div>
            <h4 className="font-semibold text-gray-900 dark:text-white mb-4">Support</h4>
            <ul className="space-y-2 text-sm text-gray-500">
              <li><Link to="/support" className="hover:text-primary transition-colors">Help Center</Link></li>
              <li><Link to="/login?role=rider" className="hover:text-primary transition-colors">Rider Portal</Link></li>
              <li><Link to="/login?role=buyer" className="hover:text-primary transition-colors">Customer Portal</Link></li>
            </ul>
          </div>

          {/* Legal */}
          <div>
            <h4 className="font-semibold text-gray-900 dark:text-white mb-4">Legal</h4>
            <ul className="space-y-2 text-sm text-gray-500">
              <li><Link to="/terms" className="hover:text-primary transition-colors">Terms of Service</Link></li>
              <li><Link to="/privacy" className="hover:text-primary transition-colors">Privacy Policy</Link></li>
            </ul>
          </div>

          {/* Newsletter */}
          <div className="col-span-2 lg:col-span-1">
            <h4 className="font-semibold text-gray-900 dark:text-white mb-4">Stay Updated</h4>
            <p className="text-sm text-gray-500 mb-3">Get exclusive deals and updates.</p>
            <form className="flex gap-2">
              <input type="email" placeholder="Email address" className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 dark:border-zinc-700 bg-transparent outline-none focus:border-primary" />
              <Button 
                  size="sm" 
                  onClick={(e) => {
                    e.preventDefault();
                    toast.success("Subscribed successfully!");
                  }}
                   >
                  Subscribe
              </Button>
            </form>
          </div>
        </div>

        <div className="max-w-7xl mx-auto px-6 pt-8 border-t border-gray-100 dark:border-zinc-900 flex flex-col md:flex-row justify-between items-center gap-4">
          <p className="text-sm text-gray-500">© {new Date().getFullYear()} Delivery App. All rights reserved.</p>
          <div className="flex gap-4">
            {/* Placeholder for payment icons if needed */}
            <span className="text-sm text-gray-400 font-medium">Secure Payments</span>
          </div>
        </div>
      </footer>
    </div>
  );
}

// Reusable Components for the Sections

function ServiceCard({ icon, title, desc }: { icon: React.ReactNode, title: string, desc: string }) {
  return (
    <div className="bg-white dark:bg-zinc-900 p-6 rounded-2xl shadow-sm border border-gray-100 dark:border-zinc-800 hover:shadow-lg transition-all hover:-translate-y-1">
      <div className="w-12 h-12 bg-primary/10 text-primary rounded-xl flex items-center justify-center mb-4">
        {icon}
      </div>
      <h3 className="font-bold text-lg text-gray-900 dark:text-white mb-2">{title}</h3>
      <p className="text-sm text-gray-500 dark:text-gray-400 leading-relaxed">{desc}</p>
    </div>
  );
}

function StepItem({ number, icon, title, desc }: { number: string, icon: React.ReactNode, title: string, desc: string }) {
  return (
    <div className="relative z-10 flex flex-col items-center text-center">
      <div className="w-20 h-20 bg-white dark:bg-zinc-900 rounded-full shadow-lg border border-gray-100 dark:border-zinc-800 flex items-center justify-center text-primary mb-6 relative">
        {icon}
        <div className="absolute -top-1 -right-1 w-7 h-7 bg-primary text-white text-sm font-bold rounded-full flex items-center justify-center border-2 border-white dark:border-zinc-950">
          {number}
        </div>
      </div>
      <h3 className="font-bold text-lg text-gray-900 dark:text-gray-100 mb-2">{title}</h3>
      <p className="text-sm text-gray-500 dark:text-gray-400 max-w-50">{desc}</p>
    </div>
  );
}