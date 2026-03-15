<h1>Resume Analyzer</h1>

<p>
A full-stack web application that analyzes resumes against job descriptions using 
<strong>AI-powered semantic matching</strong> and provides insights to help candidates 
improve their resumes and align with job requirements.
</p>

<p>
The system extracts skills, compares resumes with job descriptions, and generates 
a <strong>career matching score</strong> using modern NLP models.
</p>

<hr>

<h2>Features</h2>

<h3>Resume Upload</h3>
<p>Supports resume upload in <strong>PDF and DOCX formats</strong>.</p>

<h3>AI-Powered Resume Analysis</h3>
<p>Uses Groq AI and NLP models to analyze resume content.</p>

<h3>Semantic Job Matching</h3>
<p>Compares resumes with job descriptions using semantic similarity.</p>

<h3>Skill Extraction</h3>
<p>Automatically identifies technical and soft skills from resumes.</p>

<h3>Modern User Interface</h3>
<p>Responsive UI built with React and Tailwind CSS.</p>

<h3>Fast API Backend</h3>
<p>High-performance REST API built using FastAPI.</p>

<hr>

<h2>Tech Stack</h2>

<h3>Frontend</h3>
<ul>
<li>React 18</li>
<li>TypeScript</li>
<li>Vite</li>
<li>Tailwind CSS</li>
<li>shadcn/ui components</li>
<li>Firebase Authentication</li>
</ul>

<h3>Backend</h3>
<ul>
<li>Python</li>
<li>FastAPI</li>
<li>Groq AI</li>
<li>Sentence Transformers</li>
<li>PostgreSQL</li>
<li>PyPDF2</li>
<li>python-docx</li>
</ul>

<hr>

<h2>Project Structure</h2>

<pre>
resume-analyzer
│
├── backend
│   ├── app
│   │   ├── main.py
│   │   ├── semantic_matcher.py
│   │   └── config.py
│   └── requirements.txt
│
├── frontend
│   ├── src
│   ├── components
│   └── pages
│
├── start-project.ps1
├── stop-project.ps1
└── README.md
</pre>

<hr>

<h2>Prerequisites</h2>

<ul>
<li>Python 3.8+</li>
<li>Node.js 18+</li>
<li>PostgreSQL</li>
<li>Git</li>
</ul>

<hr>

<h2>Installation</h2>

<h3>Clone the Repository</h3>

<pre>
git clone https://github.com/gurneetkaur-9506/resume-analyzer.git
cd resume-analyzer
</pre>

<hr>

<h2>Backend Setup</h2>

<pre>
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
</pre>

<hr>

<h2>Frontend Setup</h2>

<pre>
cd frontend
npm install
</pre>

<hr>

<h2>Environment Variables</h2>

<p>Create a <strong>.env</strong> file inside the backend folder.</p>

<pre>
GROQ_API_KEY=your_api_key
DATABASE_URL=postgresql://username:password@localhost/dbname
JWT_SECRET=your_secret_key
</pre>

<hr>

<h2>Running the Application</h2>

<h3>Option 1 — Using PowerShell Scripts</h3>

<pre>
.\start-project.ps1
</pre>

<p>Stop the project:</p>

<pre>
.\stop-project.ps1
</pre>

<h3>Option 2 — Manual Start</h3>

<p>Start backend:</p>

<pre>
uvicorn app.main:app --reload
</pre>

<p>Start frontend:</p>

<pre>
npm run dev
</pre>

<hr>

<h2>Application URLs</h2>

<ul>
<li><strong>Frontend:</strong> http://localhost:8080</li>
<li><strong>Backend API:</strong> http://localhost:8000</li>
<li><strong>API Documentation:</strong> http://localhost:8000/docs</li>
</ul>

<hr>

<h2>API Endpoints</h2>

<h3>Resume Analysis</h3>

<pre>
POST /analyze-resume
</pre>

<p>Analyzes resume against job description.</p>

<h3>Health Check</h3>

<pre>
GET /health
</pre>

<p>Checks if backend service is running.</p>

<hr>

<h2>Testing</h2>

<p>Frontend tests:</p>

<pre>
npm test
</pre>

<p>Backend tests:</p>

<pre>
python -m pytest
</pre>

<hr>

<h2>Contributing</h2>

<ol>
<li>Fork the repository</li>
<li>Create a new branch</li>
</ol>

<pre>
git checkout -b feature/new-feature
</pre>

<ol start="3">
<li>Commit changes</li>
</ol>

<pre>
git commit -m "Add new feature"
</pre>

<ol start="4">
<li>Push changes</li>
</ol>

<pre>
git push origin feature/new-feature
</pre>

<ol start="5">
<li>Create a Pull Request</li>
</ol>

<hr>

<h2>License</h2>

<p>This project is licensed under the <strong>MIT License</strong>.</p>

<hr>

<h2>Author</h2>

<p>
<strong>Gurneet Kaur</strong><br>
B.Tech Electronics and Computer Engineering<br>
Dronacharya Group of Institutions
</p>

<p>
⭐ If you like this project, consider starring the repository on GitHub.
</p>
