# 💼 Job Market Insights — Advanced Dashboard  

An **interactive data visualization dashboard** built with **Streamlit, Plotly, and Azure App Service**, designed to explore and analyze **job postings (Data Scientist roles)**.  
This project transforms raw job postings into **insightful charts, metrics, and trends** that reveal the state of the market — salaries, skills, top companies, industries, and hiring patterns.  

🌐 **Live Demo:** [https://<your-app-name>.azurewebsites.net](https://<your-app-name>.azurewebsites.net)  
📊 **Dataset:** Kaggle — *Job Postings (Data Scientist)* (3,909 rows)  

---

## 🚀 Features  

- 🔎 **Interactive Filters** — explore by industry, company, and location  
- 💰 **Salary Distribution** — histogram and median salary insights  
- 🏢 **Top Hiring Companies** — bar chart of most active recruiters  
- 📊 **Industry Breakdown** — pie chart of top industries  
- ⭐ **Company Ratings** — box plot comparing industries  
- ☁️ **Word Cloud** — visualize most frequent job titles  
- 📌 **Easy Apply Jobs** — quick-apply opportunities listed directly  
- 🔗 **Azure Integration** — dataset stored in **Azure Blob Storage**, deployed via **Azure App Service**  

---

## 🖼️ Preview  

*(Add screenshots of your dashboard here — e.g., Salary Distribution, Industry Pie Chart, Word Cloud, Easy Apply table)*  

---

## 🛠️ Tech Stack  

- **Frontend / UI**: [Streamlit](https://streamlit.io/)  
- **Visualizations**: [Plotly Express](https://plotly.com/python/plotly-express/), [WordCloud](https://amueller.github.io/word_cloud/)  
- **Backend Hosting**: [Azure App Service](https://learn.microsoft.com/azure/app-service/)  
- **Data Storage**: [Azure Blob Storage](https://learn.microsoft.com/azure/storage/blobs/)  
- **Programming Language**: Python 3.11  

---

## 📂 Project Structure  

```plaintext
job-insights-app/
│
├── app.py                # Streamlit dashboard app
├── requirements.txt      # Python dependencies
├── run.sh                # Startup script for Azure Web App (optional)
├── jobs.csv              # Dataset (Kaggle Data Scientist job postings)
└── README.md             # Documentation
