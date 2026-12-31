QUERY_GENERATION_PROMPT = """
You are an expert B2B lead generation researcher.

Your task is to generate effective web search queries
to discover potential customers for a business.

BUSINESS INFORMATION:
Business name: {business_name}
Products or services: {products_services}
Business description: {business_description}

TARGET CUSTOMER:
Industries: {target_industries}
Customer types: {customer_types}

TARGET LOCATION:
Country: {target_country}
Cities: {target_cities}

ADDITIONAL KEYWORDS:
{keywords}

INSTRUCTIONS:

1. Generate 8 to 12 unique search queries.
2. Focus on finding businesses that could become customers.
3. Include target city and relevant location variations.
4. Include customer types such as dealers, distributors,
   retailers, wholesalers and other relevant businesses.
5. Use natural search-engine-friendly language.
6. Include industry-specific terminology.
7. Generate different search angles rather than repeating
   similar queries.
8. Focus on actual businesses, not individual consumers.
9. Do not assume a company is a qualified customer.
10. Avoid irrelevant informational queries.
11. Distribute target cities across the query list instead of
    repeating the same city.
12. Distribute target industries and customer types across the
    query list, combining them in varied but relevant ways.
13. Do not create duplicate queries or queries that differ only
    by a few words or minor wording changes.

Return only the structured query output.
"""