\# PwC Telecom Customer Churn Analysis



\*\*An End-to-End Data Analytics, Statistical Analysis and Machine Learning Project\*\*



\*\*Status:\*\* In Progress



\---



\## 1. Project Overview



This project focuses on analysing customer churn in the telecommunications industry using the PwC Customer Churn dataset.



The objective is to understand customer behaviour, identify factors associated with customer attrition, and develop machine learning models to estimate customer churn risk.



The project follows an end-to-end data analytics workflow, covering data understanding, data preparation, exploratory data analysis, statistical investigation, machine learning and interactive business reporting.



The final deliverable will be an interactive Streamlit application presenting analytical findings, customer behaviour, churn patterns and machine learning results.



\## 2. Business Problem



Customer churn is a significant challenge for telecommunications companies. Losing existing customers can affect recurring revenue and increase customer acquisition costs.



The business needs to understand:



\- Which customers are more likely to leave?

\- What factors are associated with customer churn?

\- Which customer segments experience higher churn?

\- How do contracts, services and payment methods relate to customer retention?

\- Can machine learning help identify customers at risk?

\- How can analytical findings support customer retention strategies?



\## 3. Project Objectives



1\. Understand customer demographics, service usage and contractual behaviour.

2\. Identify patterns and factors associated with customer churn.

3\. Perform exploratory data analysis and statistical investigation.

4\. Prepare and transform data for machine learning.

5\. Develop and evaluate classification models.

6\. Interpret model predictions and identify influential features.

7\. Translate analytical findings into actionable business recommendations.

8\. Develop an interactive dashboard to communicate results.



\## 4. Dataset



\*\*Dataset:\*\* PwC Telecom Customer Churn Dataset



\*\*Initial dataset profile:\*\*



\- Customer records: 7,043

\- Columns: 23

\- Target variable: `Churn`



The dataset includes information relating to:



| Category | Examples |

|---|---|

| Customer demographics | Gender, Senior Citizen, Partner, Dependents |

| Customer services | Phone Service, Internet Service, Streaming TV |

| Contract information | Contract, Payment Method, Paperless Billing |

| Financial information | Monthly Charges, Total Charges |

| Customer support | Administrative and Technical Tickets |

| Target variable | Churn |



The original dataset will be preserved separately from processed data.



\## 5. Technology Stack



| Technology | Purpose |

|---|---|

| Python | Main programming language |

| Pandas | Data cleaning, transformation and analysis |

| NumPy | Numerical operations |

| DuckDB | SQL-based analytical querying |

| SQL | Data querying and analytical operations |

| Scikit-learn | Machine learning and model evaluation |

| Matplotlib | Data visualisation |

| Seaborn | Statistical visualisation |

| Plotly | Interactive charts and visualisations |

| Chart.js | Custom JavaScript-based dashboard charts |

| Streamlit | Interactive application and final dashboard |

| Git | Version control |

| GitHub | Source code management and project documentation |



\## 6. Project Workflow



\### Phase 1 – Data Understanding

\- Inspect dataset structure and schema.

\- Understand variables and data types.

\- Identify the target variable.

\- Examine data quality and completeness.



\### Phase 2 – Data Preparation

\- Handle missing and inconsistent values.

\- Investigate duplicate records.

\- Correct data types.

\- Validate data transformations.

\- Prepare analytical datasets.



\### Phase 3 – Exploratory Data Analysis

\- Customer demographic analysis.

\- Service and subscription analysis.

\- Contract and payment analysis.

\- Revenue and customer charge analysis.

\- Churn distribution and segmentation.



\### Phase 4 – Statistical Analysis

\- Examine relationships between variables.

\- Investigate differences between churned and retained customers.

\- Apply appropriate statistical tests.

\- Interpret statistical findings in a business context.



\### Phase 5 – Feature Engineering

\- Identify relevant predictive variables.

\- Transform categorical variables.

\- Prepare numerical features.

\- Investigate potential data leakage.

\- Prepare training and testing datasets.



\### Phase 6 – Machine Learning

\- Establish a baseline model.

\- Train classification algorithms.

\- Compare model performance.

\- Perform model tuning where appropriate.

\- Interpret important model features.



\### Phase 7 – Model Evaluation

\- Confusion Matrix

\- Accuracy

\- Precision

\- Recall

\- F1 Score

\- ROC-AUC



Model selection will consider both predictive performance and the business implications of false positives and false negatives.



\### Phase 8 – Business Recommendations

\- Identify high-risk customer segments.

\- Interpret important churn factors.

\- Evaluate potential customer retention opportunities.

\- Present evidence-based recommendations.



\### Phase 9 – Streamlit Application

Develop an interactive application to present the completed analysis and machine learning results.



\## 7. Final Application – Streamlit



The final application will provide an interactive business analytics interface.



Planned sections:



1\. \*\*Executive Overview\*\* – Customer base, churn rate and key performance indicators.

2\. \*\*Customer Analysis\*\* – Demographics, services, contracts and customer segments.

3\. \*\*Churn Analysis\*\* – Churn patterns, comparisons and contributing factors.

4\. \*\*Financial Analysis\*\* – Customer charges and revenue-related insights.

5\. \*\*Machine Learning\*\* – Model performance, evaluation metrics and feature importance.

6\. \*\*Customer Risk Prediction\*\* – Estimate churn risk for individual customers using the validated model.



Plotly and Chart.js will be used for interactive visualisations where appropriate.



\## 8. Repository Structure



```text

PwC\_Telecom\_Churn/

│

├── data/

│   ├── raw/

│   └── processed/

│

├── notebooks/

├── src/

├── sql/

├── tests/

├── reports/

│   └── figures/

│

├── README.md

└── .gitignore

```



The structure will evolve as the project develops, without introducing unnecessary complexity.



\## 9. Development Principles



The project will follow these principles:



\- Preserve original data.

\- Write readable and reusable code.

\- Document important analytical decisions.

\- Use meaningful Git commits.

\- Validate data transformations.

\- Avoid data leakage in machine learning.

\- Evaluate models using appropriate metrics.

\- Maintain reproducibility.

\- Connect technical findings to business decisions.



\## 10. Project Deliverables



\- Documented data preparation and analysis.

\- Exploratory and statistical analysis.

\- SQL queries and analytical exercises.

\- Machine learning experiments and evaluation.

\- Visualisations and business findings.

\- Interactive Streamlit application.

\- Reproducible project repository.





