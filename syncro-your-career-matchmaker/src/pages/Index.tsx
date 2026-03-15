import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { Target, Search, Lightbulb, ArrowRight, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";

const features = [
  {
    icon: Target,
    title: "Resume Matching Score",
    description: "Get an instant percentage score showing how well your resume aligns with any job description.",
  },
  {
    icon: Search,
    title: "Skill Gap Detection",
    description: "Identify missing keywords and skills that recruiters and ATS systems are looking for.",
  },
  {
    icon: Lightbulb,
    title: "Improvement Suggestions",
    description: "Receive actionable recommendations to strengthen your resume for the target role.",
  },
];

const Index = () => {
  const navigate = useNavigate();

  return (
    <div className="soft-bg min-h-screen">
      {/* Navbar */}
      <nav className="fixed top-0 w-full z-50 bg-card/80 backdrop-blur-sm border-b border-border">
        <div className="container mx-auto flex items-center justify-between h-16 px-6">
          <img src="/syncro-logo.png" alt="Syncro Logo" className="h-10 w-auto" />
          <div className="flex items-center gap-3">
            <Button
              variant="ghost"
              onClick={() => navigate("/login")}
            >
              Log in
            </Button>
            <Button
              onClick={() => navigate("/signup")}
              className="professional-button"
            >
              Sign up
            </Button>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <section className="pt-32 pb-20 px-6">
        <div className="container mx-auto text-center max-w-4xl">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
          >
            <h1 className="text-4xl md:text-5xl font-bold tracking-tight mb-6">
              SYNCRO
            </h1>
            <p className="text-xl md:text-2xl text-muted-foreground mb-8">
              Resume & Job Description Aligner
            </p>
            <p className="text-lg text-muted-foreground max-w-2xl mx-auto mb-12 leading-relaxed">
              Upload your resume, paste any job description, and instantly discover how well you match — with actionable insights to close the gap.
            </p>
            <motion.div
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
            >
              <Button
                size="lg"
                className="text-lg px-10 py-6 gap-3 professional-button"
                onClick={() => navigate("/analyze")}
              >
                <Sparkles className="w-5 h-5" />
                Analyze My Resume
                <ArrowRight className="w-5 h-5" />
              </Button>
            </motion.div>
          </motion.div>
        </div>
      </section>

      {/* Features */}
      <section className="py-20 px-6">
        <div className="container mx-auto max-w-6xl">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.2 }}
          >
            <h2 className="text-3xl font-bold text-center mb-16">
              How It Works
            </h2>
          </motion.div>
          <div className="grid md:grid-cols-3 gap-8">
            {features.map((feature, i) => (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.4 + i * 0.15, duration: 0.5 }}
                className="professional-card hover:shadow-lg transition-all duration-300 group"
              >
                <div className="w-14 h-14 rounded-lg bg-primary/10 flex items-center justify-center mb-6 group-hover:bg-primary/20 transition-colors">
                  <feature.icon className="w-7 h-7 text-primary" />
                </div>
                <h3 className="text-xl font-semibold mb-3">
                  {feature.title}
                </h3>
                <p className="text-muted-foreground leading-relaxed">
                  {feature.description}
                </p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border py-8 px-6 mt-20">
        <div className="container mx-auto text-center text-sm text-muted-foreground">
          © 2026 SYNCRO. All rights reserved.
        </div>
      </footer>
    </div>
  );
};

export default Index;
