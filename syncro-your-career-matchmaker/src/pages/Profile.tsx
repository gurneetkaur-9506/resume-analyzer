import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { onAuthStateChanged, signOut } from "firebase/auth";
import { doc, getDoc } from "firebase/firestore";
import { getFirebaseAuth, getFirebaseDb } from "@/components/firebaseConfig";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { toast } from "react-toastify";

interface UserData {
  firstName: string;
  lastName: string;
  email: string;
  signupDate: Date;
}

const Profile = () => {
  const navigate = useNavigate();
  const [user, setUser] = useState<any>(null);
  const [userData, setUserData] = useState<UserData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const unsubscribe = onAuthStateChanged(getFirebaseAuth(), async (currentUser) => {
      console.log("Auth state changed:", currentUser ? "User logged in" : "No user");
      if (currentUser) {
        console.log("User UID:", currentUser.uid);
        setUser(currentUser);

        // Fetch user data from Firestore
        try {
          const userDocRef = doc(getFirebaseDb(), "users", currentUser.uid);
          console.log("Fetching document from path:", userDocRef.path);
          const userDoc = await getDoc(userDocRef);
          console.log("Document exists:", userDoc.exists());
          if (userDoc.exists()) {
            const data = userDoc.data();
            console.log("Document data:", data);
            setUserData({
              firstName: data.firstName,
              lastName: data.lastName,
              email: data.email,
              signupDate: data.signupDate.toDate(),
            });
          } else {
            console.log("Document does not exist for UID:", currentUser.uid);
            toast.error("Profile data not found. Please contact support or try signing up again.");
            // Optionally, you could redirect to signup or show a message
          }
        } catch (error: any) {
          console.error("Error fetching user data:", error);
          if (error.code === 'permission-denied') {
            toast.error("Permission denied. Please check Firestore security rules.");
          } else if (error.code === 'unavailable') {
            toast.error("Firestore is currently unavailable. Please try again later.");
          } else {
            toast.error("Failed to load profile data: " + error.message);
          }
        }
      } else {
        // No user is signed in, redirect to login
        navigate("/login");
      }
      setLoading(false);
    });

    return () => unsubscribe();
  }, [navigate]);

  const handleLogout = async () => {
    try {
      await signOut(getFirebaseAuth());
      toast.success("Logged out successfully!");
      navigate("/login");
    } catch (error) {
      toast.error("Failed to log out. Please try again.");
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <img src="/syncro-logo.png" alt="SYNCRO" className="h-10 mx-auto mb-6" />
          <p>Loading profile...</p>
        </div>
      </div>
    );
  }

  if (!user || !userData) {
    return null; // Will redirect via useEffect
  }

  return (
    <div className="min-h-screen bg-background flex items-center justify-center px-6">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <img src="/syncro-logo.png" alt="SYNCRO" className="h-10 mx-auto mb-6" />
          <h1 className="text-2xl font-bold font-display text-foreground">Your Profile</h1>
          <p className="text-sm text-muted-foreground mt-1">Manage your account information</p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Account Details</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label className="text-sm font-medium">First Name</Label>
              <p className="text-sm text-muted-foreground">{userData.firstName}</p>
            </div>
            <div>
              <Label className="text-sm font-medium">Last Name</Label>
              <p className="text-sm text-muted-foreground">{userData.lastName}</p>
            </div>
            <div>
              <Label className="text-sm font-medium">Email</Label>
              <p className="text-sm text-muted-foreground">{userData.email}</p>
            </div>
            <div>
              <Label className="text-sm font-medium">Member Since</Label>
              <p className="text-sm text-muted-foreground">
                {userData.signupDate.toLocaleDateString()}
              </p>
            </div>
            <Button onClick={handleLogout} variant="outline" className="w-full mt-6">
              Log Out
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default Profile;