import { useState, useEffect } from "react";
import { useNavigate, Link } from "react-router-dom";
import { createUserWithEmailAndPassword, onAuthStateChanged } from "firebase/auth";
import { doc, setDoc } from "firebase/firestore";
import { getFirebaseAuth, getFirebaseDb } from "@/components/firebaseConfig";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { toast } from "react-toastify";

const Signup = () => {
  const navigate = useNavigate();
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [user, setUser] = useState<any>(null);

  useEffect(() => {
    const unsubscribe = onAuthStateChanged(getFirebaseAuth(), (currentUser) => {
      setUser(currentUser);
    });
    return () => unsubscribe();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    try {
      // Create user with Firebase Authentication
      const userCredential = await createUserWithEmailAndPassword(getFirebaseAuth(), email, password);
      const user = userCredential.user;
      console.log("User created with UID:", user.uid);

      // Save additional user info to Firestore
      const userData = {
        firstName,
        lastName,
        email,
        signupDate: new Date(),
      };
      console.log("Saving user data to Firestore:", userData);
      await setDoc(doc(getFirebaseDb(), "users", user.uid), userData);
      console.log("User data saved successfully");

      // Show success toast
      toast.success("Account created successfully!");

      // Redirect to Profile page
      navigate("/home");
    } catch (err: any) {
      console.error("Signup error:", err);
      if (err.code === 'permission-denied') {
        toast.error("Permission denied. Please check Firestore security rules.");
      } else if (err.code === 'unavailable') {
        toast.error("Firestore is currently unavailable. Please try again later.");
      } else {
        toast.error(err.message || "Signup failed. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-background flex items-center justify-center px-6">
      <div className="w-full max-w-sm">
        <div className="text-center mb-8">
          <img src="/syncro-logo.png" alt="SYNCRO" className="h-10 mx-auto mb-6" />
          <h1 className="text-2xl font-bold font-display text-foreground">Create your account</h1>
          <p className="text-sm text-muted-foreground mt-1">Start optimizing your resume today</p>
        </div>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <Label htmlFor="firstName">First Name</Label>
            <Input
              id="firstName"
              value={firstName}
              onChange={(e) => setFirstName(e.target.value)}
              required
              className="mt-1.5"
              disabled={loading}
            />
          </div>
          <div>
            <Label htmlFor="lastName">Last Name</Label>
            <Input
              id="lastName"
              value={lastName}
              onChange={(e) => setLastName(e.target.value)}
              required
              className="mt-1.5"
              disabled={loading}
            />
          </div>
          <div>
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="mt-1.5"
              disabled={loading}
            />
          </div>
          <div>
            <Label htmlFor="password">Password</Label>
            <Input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="mt-1.5"
              disabled={loading}
            />
          </div>
          <Button type="submit" className="w-full py-5" size="lg" disabled={loading}>
            {loading ? "Creating account..." : "Create account"}
          </Button>
          {user && (
            <Button
              onClick={() => navigate("/home")}
              className="w-full py-5 mt-4"
              size="lg"
              variant="outline"
            >
              Go to Home
            </Button>
          )}
        </form>
        <p className="text-center text-sm text-muted-foreground mt-6">
          Already have an account?{" "}
          <Link to="/login" className="text-primary font-medium hover:underline">Sign in</Link>
        </p>
      </div>
    </div>
  );
};

export default Signup;
