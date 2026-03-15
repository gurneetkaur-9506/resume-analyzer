import { useLocation, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowLeft, CheckCircle2, XCircle, Lightbulb, Download, Heart, MessageSquare, Eye } from "lucide-react";
import { Button } from "@/components/ui/button";
import { CircularProgressbar, buildStyles } from "react-circular-progressbar";
import "react-circular-progressbar/dist/styles.css";
import html2pdf from "html2pdf.js";
import { useRef } from "react";

const mockData = {
  match_score: 78,
  strict_match_score: 72,
  flexible_match_score: 85,
  matching_skills: ["Python", "SQL", "Machine Learning", "Data Analysis", "Git"],
  missing_skills: ["Docker", "Kubernetes", "AWS", "Terraform", "CI/CD"],
  improvement_suggestions: [
    "Excellent match! Your resume strongly aligns with this job.",
    "To make it perfect, consider adding experience with: Docker, Kubernetes",
    "Use keywords from the job description in your resume",
    "Quantify your achievements with specific numbers and results"
  ],
  sentiment: "positive",
  professional_tone: "high",
  communication_clarity: "clear",
  sentiment_analysis: {
    sentiment: "positive",
    confidence_level: "high",
    professional_tone: "high",
    communication_clarity: "clear",
    summary: "The resume demonstrates strong confidence and clear communication with a professional tone throughout."
  }
};

type AnalysisResult = {
  match_score: number;
  strict_match_score?: number;
  flexible_match_score?: number;
  matching_skills: string[];
  missing_skills: string[];
  improvement_suggestions: string[];
  sentiment: string;
  professional_tone: string;
  communication_clarity: string;
  sentiment_analysis?: {
    sentiment: string;
    confidence_level: string;
    professional_tone: string;
    communication_clarity: string;
    summary: string;
  };
};

const Results = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const data: AnalysisResult = (location.state?.analysis as AnalysisResult | undefined) ?? mockData;
  const resultsRef = useRef<HTMLDivElement>(null);

  const handleExportPDF = () => {
    if (resultsRef.current) {
      const opt = {
        margin: 1,
        filename: 'resume-analysis-report.pdf',
        image: { type: 'jpeg', quality: 0.98 },
        html2canvas: { scale: 2 },
        jsPDF: { unit: 'in', format: 'letter', orientation: 'portrait' }
      };
      html2pdf().set(opt).from(resultsRef.current).save();
    }
  };

  return (
    <div className="soft-bg min-h-screen flex flex-col items-center justify-center p-4">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="text-center mb-8"
      >
        <h1 className="text-3xl font-bold mb-4 text-center">
          Synchro
        </h1>
        <p className="text-lg text-center text-muted-foreground mb-8">
          Your resume analysis is ready!
        </p>
      </motion.div>

      {/* Navigation */}
      <div className="w-full max-w-6xl flex justify-between items-center mb-8">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => navigate("/analyze")}
          className="gap-2"
        >
          <ArrowLeft className="w-4 h-4" /> New Analysis
        </Button>
        <Button
          variant="outline"
          size="sm"
          className="gap-2"
          onClick={handleExportPDF}
        >
          <Download className="w-4 h-4" /> Export Report
        </Button>
      </div>

      <motion.div
        ref={resultsRef}
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, delay: 0.2 }}
        className="w-full max-w-6xl"
      >
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Match Score */}
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.6, delay: 0.4 }}
            className="professional-card flex flex-col items-center justify-center"
          >
            <h2 className="text-xl font-semibold mb-4">Match Score</h2>
            <div className="w-40 h-40 mb-4">
              <CircularProgressbar
                value={data.match_score}
                text={`${data.match_score}%`}
                styles={buildStyles({
                  pathColor: data.match_score >= 70 ? '#16a34a' : data.match_score >= 50 ? '#ca8a04' : '#dc2626',
                  textColor: '#374151',
                  trailColor: '#e5e7eb',
                  textSize: "16px",
                })}
              />
            </div>
            <p className="text-sm text-muted-foreground text-center">
              How well your resume matches this job
            </p>
          </motion.div>

          {/* Skills */}
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.6, delay: 0.6 }}
            className="professional-card"
          >
            <h2 className="text-xl font-semibold mb-4">Skills</h2>
            <div className="mb-4">
              <h3 className="font-medium flex items-center gap-2 mb-2 text-green-700">
                <CheckCircle2 className="w-4 h-4" /> Matching Skills
              </h3>
              <div className="flex flex-wrap gap-2">
                {data.matching_skills.map((skill) => (
                  <span
                    key={skill}
                    className="skill-tag skill-tag-matching"
                  >
                    {skill}
                  </span>
                ))}
              </div>
            </div>

            <div className="mb-4">
              <h3 className="font-medium flex items-center gap-2 mb-2 text-red-700">
                <XCircle className="w-4 h-4" /> Skills to Improve
              </h3>
              <div className="flex flex-wrap gap-2">
                {data.missing_skills.map((skill) => (
                  <span
                    key={skill}
                    className="skill-tag skill-tag-missing"
                  >
                    {skill}
                  </span>
                ))}
              </div>
            </div>
          </motion.div>

          {/* Suggestions */}
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.6, delay: 0.8 }}
            className="professional-card lg:col-span-2"
          >
            <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
              <Lightbulb className="w-5 h-5 text-yellow-500" /> Improvement Suggestions
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {data.improvement_suggestions.map((suggestion, i) => (
                <div
                  key={i}
                  className="bg-muted/50 rounded-lg p-4 border border-border"
                >
                  <div className="flex items-start gap-3">
                    <span className="w-6 h-6 rounded-full bg-primary text-primary-foreground flex items-center justify-center text-xs font-semibold shrink-0 mt-0.5">
                      {i + 1}
                    </span>
                    <p className="text-sm text-foreground">{suggestion}</p>
                  </div>
                </div>
              ))}
            </div>
          </motion.div>

          {/* Sentiment Analysis */}
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.6, delay: 1.0 }}
            className="professional-card"
          >
            <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
              <Heart className="w-5 h-5 text-pink-500" /> Resume Tone & Style
            </h2>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Heart className="w-4 h-4 text-pink-500" />
                  <span className="text-sm text-muted-foreground">Sentiment</span>
                </div>
                <span className="capitalize font-medium">{data.sentiment}</span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <MessageSquare className="w-4 h-4 text-blue-500" />
                  <span className="text-sm text-muted-foreground">Professional Tone</span>
                </div>
                <span className="capitalize font-medium">{data.professional_tone}</span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Eye className="w-4 h-4 text-purple-500" />
                  <span className="text-sm text-muted-foreground">Communication Clarity</span>
                </div>
                <span className="capitalize font-medium">{data.communication_clarity}</span>
              </div>
            </div>
            {data.sentiment_analysis?.summary && (
              <div className="mt-4 p-3 bg-muted/50 rounded-lg border border-border">
                <p className="text-sm text-foreground">{data.sentiment_analysis.summary}</p>
              </div>
            )}
          </motion.div>

          {/* Additional Scores */}
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.6, delay: 1.2 }}
            className="professional-card"
          >
            <h2 className="text-xl font-semibold mb-4">Detailed Scores</h2>
            <div className="space-y-4">
              <div>
                <div className="flex justify-between items-center mb-2">
                  <span className="text-sm text-muted-foreground">Overall Match</span>
                  <span className="font-medium">{data.match_score}%</span>
                </div>
                <div className="w-full bg-muted rounded-full h-2">
                  <div
                    className={`h-2 rounded-full transition-all duration-1000 ${
                      data.match_score >= 70 ? 'bg-green-500' : data.match_score >= 50 ? 'bg-yellow-500' : 'bg-red-500'
                    }`}
                    style={{ width: `${data.match_score}%` }}
                  ></div>
                </div>
              </div>
              {data.strict_match_score !== undefined && (
                <div>
                  <div className="flex justify-between items-center mb-2">
                    <span className="text-sm text-muted-foreground">Strict Match</span>
                    <span className="font-medium">{data.strict_match_score}%</span>
                  </div>
                  <div className="w-full bg-muted rounded-full h-2">
                    <div
                      className="bg-blue-500 h-2 rounded-full transition-all duration-1000"
                      style={{ width: `${data.strict_match_score}%` }}
                    ></div>
                  </div>
                </div>
              )}
              {data.flexible_match_score !== undefined && (
                <div>
                  <div className="flex justify-between items-center mb-2">
                    <span className="text-sm text-muted-foreground">Flexible Match</span>
                    <span className="font-medium">{data.flexible_match_score}%</span>
                  </div>
                  <div className="w-full bg-muted rounded-full h-2">
                    <div
                      className="bg-green-500 h-2 rounded-full transition-all duration-1000"
                      style={{ width: `${data.flexible_match_score}%` }}
                    ></div>
                  </div>
                </div>
              )}
            </div>
          </motion.div>
        </div>

        {/* Action Button */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 1.4 }}
          className="mt-8 text-center"
        >
          <Button
            className="professional-button px-8 py-3 text-lg"
            onClick={() => navigate("/analyze")}
          >
            Analyze Another Resume
          </Button>
        </motion.div>
      </motion.div>
    </div>
  );
};

export default Results;
