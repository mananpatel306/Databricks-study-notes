# Databricks notebook source
# MAGIC %md
# MAGIC # 01. Unity Catalog (UC)
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## 1. What It Is
# MAGIC **Unity Catalog** is Databricks' centralized governance layer that manages **access control, auditing, data lineage, and data discovery** for all data and AI assets across multiple workspaces in a single cloud account.
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## 2. Why It Is Needed (The Problem It Solves)
# MAGIC * **Before Unity Catalog:** Every Databricks workspace had its own separate, isolated `hive_metastore`. If a company had 5 workspaces (Dev, QA, Prod, Finance, Marketing), admins had to manually recreate users and permissions in every single workspace, attach IAM roles/service principals to individual clusters, and deal with zero cross-workspace lineage.
# MAGIC * **With Unity Catalog:** Users, groups, and permissions are elevated to the **Account Level**. You define governance rules once, and they apply consistently across every workspace connected to the metastore.
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## 3. When & In What Cases You Need It
# MAGIC | Use Case | How Unity Catalog Solves It |
# MAGIC | :--- | :--- |
# MAGIC | **Multi-Workspace Collaboration** | Safely share a single `prod` dataset across Data Engineering, Data Science, and BI workspaces without duplicating files. |
# MAGIC | **PII & Compliance (GDPR / HIPAA)** | Enforce **Row-Level Security** (e.g., `region = 'EU'`) and **Column-Level Masking** (hiding SSNs/emails) using standard SQL functions. |
# MAGIC | **Impact Analysis & Debugging** | Trace upstream and downstream dependencies down to the **column level** before altering a table schema. |
# MAGIC | **Unstructured Data & AI Assets** | Govern non-tabular files (PDFs, images, raw JSON) via **Volumes**, alongside ML models and functions under one permission model. |
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## 4. Core Architecture: The 3-Level Namespace
# MAGIC Unlike traditional databases (`schema.table`), Unity Catalog enforces a **3-level namespace** (`catalog.schema.object`) sitting underneath a regional **Account Metastore**:
# MAGIC
# MAGIC ```text
# MAGIC Account Metastore (1 per cloud region)
# MAGIC  ├── Storage Credentials & External Locations (Connects UC to S3 / ADLS / GCS)
# MAGIC  └── Catalog (e.g., prod_sales, dev_finance)       <-- Environment or Business Unit isolation
# MAGIC       └── Schema / Database (e.g., bronze, silver) <-- Logical grouping
# MAGIC            ├── Managed / External Tables           <-- Structured tabular data
# MAGIC            ├── Views                               <-- Saved queries / dynamic masking
# MAGIC            ├── Volumes                             <-- Unstructured files (CSV, PDF, images)
# MAGIC            └── Functions & ML Models               <-- Registered UDFs and AI assets
# MAGIC ```
# MAGIC
# MAGIC ### Quick Comparison: Managed vs. External Tables
# MAGIC | Feature | Managed Table (Default & Recommended) | External Table |
# MAGIC | :--- | :--- | :--- |
# MAGIC | **Storage Location** | Managed automatically by UC inside the catalog/schema's root storage. | Specified explicitly via a `LOCATION` path (pointing to an External Location). |
# MAGIC | **On `DROP TABLE`** | Deletes **both** metadata and underlying Parquet/Delta files. | Deletes **only** metadata in UC; underlying cloud files remain intact. |
# MAGIC | **Best Used For** | All new tables created inside Databricks (gets automatic predictive optimization). | Legacy data shared with external engines or existing cloud buckets. |

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Hands-On SQL Sandbox (Runnable in Free Edition)
# MAGIC Run the cells below to practice creating a 3-level namespace, managed tables, volumes, and inspecting permissions.

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Step 1: Create a Catalog and Schema (3-level namespace)
# MAGIC CREATE CATALOG IF NOT EXISTS study_retail;
# MAGIC CREATE SCHEMA IF NOT EXISTS study_retail.gold;
# MAGIC
# MAGIC -- Set default catalog and schema for convenience (optional)
# MAGIC USE CATALOG study_retail;
# MAGIC USE SCHEMA gold;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Step 2: Create a Managed Table (no LOCATION clause needed)
# MAGIC CREATE OR REPLACE TABLE study_retail.gold.customer_orders (
# MAGIC   order_id INT,
# MAGIC   customer_email STRING,
# MAGIC   region STRING,
# MAGIC   amount DECIMAL(10, 2)
# MAGIC );
# MAGIC
# MAGIC INSERT INTO study_retail.gold.customer_orders VALUES
# MAGIC   (101, 'alice@example.com', 'APAC', 250.00),
# MAGIC   (102, 'bob@example.com', 'EMEA', 480.50),
# MAGIC   (103, 'charlie@example.com', 'NA', 125.75);
# MAGIC
# MAGIC -- Query using the full 3-level namespace
# MAGIC SELECT region, COUNT(*) AS total_orders, SUM(amount) AS revenue
# MAGIC FROM study_retail.gold.customer_orders
# MAGIC GROUP BY region;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Step 3: Create a Volume for unstructured/raw files (CSV, JSON, PDF)
# MAGIC CREATE VOLUME IF NOT EXISTS study_retail.gold.raw_files;
# MAGIC
# MAGIC -- Verify the Volume path (accessible via /Volumes/<catalog>/<schema>/<volume>/)
# MAGIC DESCRIBE VOLUME study_retail.gold.raw_files;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Step 4: Inspect metadata and grants
# MAGIC -- Note: In enterprise accounts, you grant permissions to Account-level groups like this:
# MAGIC -- GRANT USE CATALOG ON CATALOG study_retail TO `bi_analysts`;
# MAGIC -- GRANT USE SCHEMA ON SCHEMA study_retail.gold TO `bi_analysts`;
# MAGIC -- GRANT SELECT ON TABLE study_retail.gold.customer_orders TO `bi_analysts`;
# MAGIC
# MAGIC SHOW GRANTS ON TABLE study_retail.gold.customer_orders;

# COMMAND ----------

# MAGIC %md
# MAGIC ## 6. Quick Revision Checklist (30-Second Review)
# MAGIC - **Metastore:** Top-level container in a region (one per region per account).
# MAGIC - **3-Level Namespace:** `catalog.schema.table` (or `volume` / `function` / `model`).
# MAGIC - **Privilege Inheritance:** To query a table, a user needs `USE CATALOG` + `USE SCHEMA` + `SELECT` on the table.
# MAGIC - **Volumes:** Governed cloud storage paths (`/Volumes/catalog/schema/volume/`) for non-tabular files.
# MAGIC - **Lineage:** Automatically captured at both table and column levels for notebooks, jobs, and SQL queries.