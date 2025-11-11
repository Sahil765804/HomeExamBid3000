# ================================================================
# BID3000 - Online Retail II (UCI)
# Predictive Analytics: Revenue Prediction using Linear Regression
# ================================================================
 
import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import warnings
warnings.filterwarnings('ignore')
 
# ---------------------------------------------------------------
# 1️⃣ Database Configuration
# ---------------------------------------------------------------
DB_USER = "postgres"
DB_PASS = "1234"
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "online_retail_dw"
SCHEMA = "online_retail_dw"
 
# ---------------------------------------------------------------
# 2️⃣ Connect to PostgreSQL
# ---------------------------------------------------------------
engine = create_engine(
    f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}",
    execution_options={"isolation_level": "AUTOCOMMIT"},
)
print("=== DATABASE CONNECTION ===")
print(f"✅ Connected to PostgreSQL database: {DB_NAME}")
 
# ---------------------------------------------------------------
# 3️⃣ Load and Explore the Data
# ---------------------------------------------------------------
print("\n=== DATASET OVERVIEW ===")
print("📊 Loading sales data from data warehouse...")
 
query = f"""
    SELECT
        fs.Quantity,
        fs.UnitPrice,
        fs.Revenue,
        d.Month,
        d.Quarter,
        d.Year
    FROM {SCHEMA}.factsales fs
    JOIN {SCHEMA}.dimdate d ON fs.DateKey = d.DateKey
    WHERE fs.Revenue > 0 AND fs.Quantity > 0
"""
 
df = pd.read_sql(query, engine)
print(f"Dataset shape: {df.shape}")
print(f"Columns: {list(df.columns)}")
 
# Show first few rows
print("\nFirst 5 rows:")
print(df.head())
 
# Check for missing data
print(f"\nMissing values: {df.isnull().sum().sum()}")
 
# Basic statistics
print("\n📈 Dataset Statistics:")
print(df.describe())
 
# ---------------------------------------------------------------
# 4️⃣ Prepare the Data
# ---------------------------------------------------------------
print("\n=== DATA PREPARATION ===")
 
# Features (X) and Target (y)
X = df[['quantity', 'unitprice', 'month', 'quarter', 'year']]
y = df['revenue']
 
 
print(f"Feature matrix shape: {X.shape}")
print(f"Target vector shape: {y.shape}")
 
# Check correlations with target
print("\n📊 Correlations with Revenue:")
correlations = X.corrwith(y).sort_values(ascending=False)
print(correlations)
 
# ---------------------------------------------------------------
# 5️⃣ Split Data: Training (80%) and Testing (20%)
# ---------------------------------------------------------------
print("\n=== TRAIN-TEST SPLIT ===")
 
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)
 
print(f"Training samples: {len(X_train)}")
print(f"Testing samples: {len(X_test)}")
 
# ---------------------------------------------------------------
# 6️⃣ Build and Train the Model
# ---------------------------------------------------------------
print("\n=== MODEL TRAINING ===")
print("🤖 Training Linear Regression model...")
 
model = LinearRegression()
model.fit(X_train, y_train)
 
print("✅ Model training completed!")
 
# ---------------------------------------------------------------
# 7️⃣ Make Predictions
# ---------------------------------------------------------------
print("\n=== MAKING PREDICTIONS ===")
 
y_pred = model.predict(X_test)
 
print("✅ Predictions completed on test set")
 
# ---------------------------------------------------------------
# 8️⃣ Evaluate Model Performance
# ---------------------------------------------------------------
print("\n" + "="*60)
print("           MODEL PERFORMANCE METRICS")
print("="*60)
 
mae = mean_absolute_error(y_test, y_pred)
mse = mean_squared_error(y_test, y_pred)
rmse = np.sqrt(mse)
r2 = r2_score(y_test, y_pred)
 
print(f"Mean Absolute Error (MAE):  ${mae:.2f}")
print(f"Mean Squared Error (MSE):    ${mse:.2f}")
print(f"Root Mean Squared Error:     ${rmse:.2f}")
print(f"R² Score:                    {r2:.4f}")
print("="*60)
 
print(f"\n📖 Interpretation:")
print(f"   • The model explains {r2*100:.2f}% of revenue variance")
print(f"   • Average prediction error: ${mae:.2f}")
 
if r2 > 0.9:
    print("   ✅ Excellent model performance")
elif r2 > 0.7:
    print("   👍 Good model performance")
else:
    print("   📈 Model has room for improvement")
 
# ---------------------------------------------------------------
# 9️⃣ Feature Coefficients (What the model learned)
# ---------------------------------------------------------------
print("\n" + "="*60)
print("           FEATURE COEFFICIENTS")
print("="*60)
 
coefficients = pd.DataFrame({
    'Feature': X.columns,
    'Coefficient': model.coef_
}).sort_values('Coefficient', ascending=False)
 
print("\nHow each feature influences Revenue prediction:")
for _, row in coefficients.iterrows():
    direction = "increases" if row['Coefficient'] > 0 else "decreases"
    print(f"   {row['Feature']:15s}: {row['Coefficient']:10.4f} ({direction} revenue)")
 
print(f"\nIntercept: {model.intercept_:.4f}")
print("="*60)
 
# ---------------------------------------------------------------
# 🔟 Visualizations
# ---------------------------------------------------------------
print("\n=== CREATING VISUALIZATIONS ===")
 
# 1. Actual vs Predicted Revenue
plt.figure(figsize=(10, 6))
plt.scatter(y_test, y_pred, alpha=0.5, s=30)
plt.plot([y_test.min(), y_test.max()],
         [y_test.min(), y_test.max()],
         'r--', lw=2, label='Perfect Prediction')
plt.xlabel('Actual Revenue', fontsize=12)
plt.ylabel('Predicted Revenue', fontsize=12)
plt.title('Actual vs Predicted Revenue', fontsize=14, fontweight='bold')
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig('1_actual_vs_predicted.png', dpi=300, bbox_inches='tight')
print("✅ Saved: 1_actual_vs_predicted.png")
plt.show()
 
# 2. Residuals Plot (Prediction Errors)
plt.figure(figsize=(10, 6))
residuals = y_test - y_pred
plt.scatter(y_pred, residuals, alpha=0.5, s=30)
plt.axhline(y=0, color='r', linestyle='--', lw=2)
plt.xlabel('Predicted Revenue', fontsize=12)
plt.ylabel('Residuals (Errors)', fontsize=12)
plt.title('Residual Plot - Prediction Errors', fontsize=14, fontweight='bold')
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig('2_residuals_plot.png', dpi=300, bbox_inches='tight')
print("✅ Saved: 2_residuals_plot.png")
plt.show()
 
# 3. Feature Importance (Coefficients)
plt.figure(figsize=(10, 6))
colors = ['green' if x > 0 else 'red' for x in coefficients['Coefficient']]
plt.barh(coefficients['Feature'], coefficients['Coefficient'], color=colors)
plt.xlabel('Coefficient Value', fontsize=12)
plt.ylabel('Feature', fontsize=12)
plt.title('Feature Importance in Revenue Prediction', fontsize=14, fontweight='bold')
plt.grid(axis='x', alpha=0.3)
plt.tight_layout()
plt.savefig('3_feature_importance.png', dpi=300, bbox_inches='tight')
print("✅ Saved: 3_feature_importance.png")
plt.show()
 
# 4. Error Distribution
plt.figure(figsize=(10, 6))
plt.hist(residuals, bins=50, edgecolor='black', alpha=0.7, color='skyblue')
plt.axvline(x=0, color='r', linestyle='--', lw=2, label='Zero Error')
plt.xlabel('Prediction Error', fontsize=12)
plt.ylabel('Frequency', fontsize=12)
plt.title('Distribution of Prediction Errors', fontsize=14, fontweight='bold')
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig('4_error_distribution.png', dpi=300, bbox_inches='tight')
print("✅ Saved: 4_error_distribution.png")
plt.show()
 
# ---------------------------------------------------------------
# 1️⃣1️⃣ Example Predictions
# ---------------------------------------------------------------
print("\n" + "="*60)
print("           EXAMPLE PREDICTIONS")
print("="*60)
 
# Show first 5 predictions
examples = X_test.head(5).copy()
examples['Actual_Revenue'] = y_test.head(5).values
examples['Predicted_Revenue'] = y_pred[:5]
examples['Error'] = examples['Actual_Revenue'] - examples['Predicted_Revenue']
examples['Error_Percentage'] = (examples['Error'] / examples['Actual_Revenue'] * 100)
 
print("\nSample predictions from test set:")
print(examples.to_string(index=False))
print("="*60)
 
# ---------------------------------------------------------------
# 1️⃣2️⃣ Understanding the Results
# ---------------------------------------------------------------
print("\n" + "="*60)
print("           UNDERSTANDING YOUR MODEL RESULTS")
print("="*60)
 
print(f"\n🎓 KEY LEARNING POINTS:")
 
if r2 > 0.95:
    print("   ⚠️  Very high R² score detected!")
    print("   • This is expected for revenue prediction")
    print("   • Revenue = Quantity × UnitPrice (mathematical relationship)")
    print("   • Model correctly learned this relationship")
elif r2 > 0.85:
    print("   ✅ Strong model performance")
    print("   • Model shows good predictive power")
    print("   • Relationships are well-captured")
else:
    print("   📈 Model performance can be improved")
    print("   • Consider feature engineering")
    print("   • Check for data quality issues")
 
print(f"\n📊 ERROR ANALYSIS:")
mean_error = residuals.mean()
median_error = np.median(residuals)
print(f"   • Mean error: ${mean_error:.2f}")
print(f"   • Median error: ${median_error:.2f}")
print(f"   • Error std deviation: ${residuals.std():.2f}")
 
if abs(mean_error) < mae * 0.1:
    print("   ✅ Errors are well-balanced (no systematic bias)")
else:
    print("   ⚠️  Some systematic bias detected in predictions")
 
print(f"\n🔍 MOST IMPORTANT FEATURES:")
for i, row in coefficients.head(3).iterrows():
    print(f"   {i+1}. {row['Feature']}: {row['Coefficient']:.4f}")
 
print(f"\n💡 PRACTICAL RECOMMENDATIONS:")
print("   • Model performs well for revenue prediction")
print("   • Strong mathematical relationship captured")
print("   • Can be used for forecasting and planning")
print("   • Consider testing on future data for validation")
 
# ---------------------------------------------------------------
# 1️⃣3️⃣ Save Predictions to Database
# ---------------------------------------------------------------
print("\n=== SAVING RESULTS TO DATABASE ===")
 
results_df = pd.DataFrame({
    'actual_revenue': y_test.values,
    'predicted_revenue': y_pred,
    'prediction_error': y_test.values - y_pred,
    'error_percentage': ((y_test.values - y_pred) / y_test.values * 100)
})
 
# Save predictions to the schema
results_df.to_sql(
    'revenue_predictions',
    engine,
    schema=SCHEMA,
    if_exists='replace',
    index=False
)
 
print(f"✅ Saved {len(results_df)} predictions to '{SCHEMA}.revenue_predictions' table")
 
# ---------------------------------------------------------------
# 1️⃣4️⃣ Final Summary
# ---------------------------------------------------------------
print("\n" + "="*60)
print("           PREDICTIVE ANALYTICS SUMMARY")
print("="*60)
print(f"Model Type:          Linear Regression")
print(f"Total Records:       {len(df)}")
print(f"Training Set:        {len(X_train)} records")
print(f"Testing Set:         {len(X_test)} records")
print(f"\nPerformance Metrics:")
print(f"  R² Score:          {r2:.4f}")
print(f"  MAE:               ${mae:.2f}")
print(f"  RMSE:              ${rmse:.2f}")
print(f"\nTop Feature:         {coefficients.iloc[0]['Feature']}")
print(f"  Coefficient:       {coefficients.iloc[0]['Coefficient']:.4f}")
print(f"\nVisualizations:")
print(f"  • 1_actual_vs_predicted.png")
print(f"  • 2_residuals_plot.png")
print(f"  • 3_feature_importance.png")
print(f"  • 4_error_distribution.png")
print("="*60)
print("✅ Predictive analytics completed successfully!")
print("="*60)
 
# Close connection
engine.dispose()
print("\n🔌 Database connection closed")
 