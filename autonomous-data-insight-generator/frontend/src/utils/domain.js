/**
 * Detects the data domain (e.g., Sales, HR) based on row keys
 * and provides appropriate labels.
 */
export function getDomainConfig(rows = []) {
  const firstRow = rows[0] || {};
  const keys = Object.keys(firstRow).map(k => k.toLowerCase());

  // Heuristic: If we see common HR/Salary terms
  const isHR = keys.some(k => 
    k.includes('salary') || 
    k.includes('job_title') || 
    k.includes('years_of_experience') ||
    k.includes('education')
  );

  if (isHR) {
    return {
      persona: 'HR',
      labels: {
        revenue: 'Salary',
        total_revenue: 'Total Salary',
        avg_revenue: 'Avg Salary',
        max_revenue: 'Max Salary',
        product: 'Job Title',
        unique_products: 'Job Titles',
        units_sold: 'Headcount',
        total_units: 'Total Employees',
        region: 'Location',
        trend_title: 'Daily Salary Trend',
        by_product_title: 'Salary by Job Title',
        share_title: 'Salary Share by Location'
      }
    };
  }

  // Default: Sales Persona
  return {
    persona: 'Sales',
    labels: {
      revenue: 'Revenue',
      total_revenue: 'Total Revenue',
      avg_revenue: 'Avg Transaction',
      max_revenue: 'Max Transaction',
      product: 'Product',
      unique_products: 'Products',
      units_sold: 'Units Sold',
      total_units: 'Total Units',
      region: 'Region',
      trend_title: 'Daily Revenue Trend',
      by_product_title: 'Revenue by Product',
      share_title: 'Revenue Share by Region'
    }
  };
}

export function fmtHeader(key) {
  return key
    .split('_')
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
}
