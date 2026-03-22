import os
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables and initialize OpenAI client
load_dotenv()
client = OpenAI(
    base_url = "https://openai.vocareum.com/v1",
    api_key="voc-20861312521598744471837696bbc4c8e5255.20197599"
    )

# --- Helper Function for API Calls ---
def call_openai(system_prompt, user_prompt, model="gpt-3.5-turbo"):
    """Simple wrapper for OpenAI API calls."""
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0
    )
    return response.choices[0].message.content


# --- Agents for Different Retail Tasks ---

def product_researcher_agent(query):
    """Product researcher agent gathers product information."""
    system_prompt = """You are a product research agent for a retail company. Your task is to provide 
    structured information about products, market trends, and competitor pricing."""
    
    user_prompt = f"Research this product thoroughly: {query}"
    return call_openai(system_prompt, user_prompt)


def customer_analyzer_agent(query):
    """Customer analyzer agent processes customer data and feedback."""
    system_prompt = """You are a customer analysis agent. Your task is to analyze customer feedback, 
    preferences, and purchasing patterns."""
    
    user_prompt = f"Analyze customer behavior for: {query}"
    return call_openai(system_prompt, user_prompt)


def pricing_strategist_agent(query, product_data=None, customer_data=None):
    """Pricing strategist agent recommends optimal pricing."""
    system_prompt = """You are a pricing strategist agent. Your task is to recommend optimal pricing 
    strategies based on product research and customer analysis."""
    
    # TODO: Implement this function
    # It should use product_data and customer_data to inform the pricing strategy
    user_prompt = f"Your task is to use the information about products, market trend, and competitor pricing as provided here: {product_data} and the customer feedback, preferences and purchasing patterns as provided here: {customer_data} and come with recommendation that provides optimal pricing"
    return call_openai(system_prompt, user_prompt)


# --- Routing Agent with LLM-Based Task Determination ---
def routing_agent(query, *args):
    """Routing agent that determines which agent to use based on the query."""
    system_prompt = """You are a retail routing agent and tasked to route user query to appropriate
    agent for further processing. 
    Reply "PRODUCT_AGENT" if the user query is about retail product research (e.g. products, market trends and competitors), reply {"PRODUCT_RESEARCH"}
    Reply "CUSTOMER_AGENT" if the user query is about customer feedback preferences and purchaign patterns
    Reply "PRICING_AGENT" if the user query is about determining appropriate pricing strategy given the customer and product data.
    Reply "NONE" if you could not determine where to route the query
    
    Your response should be one word from this list ["PRODUCT_AGENT", "CUSTOMER_AGENT", "PRICING_AGENT", "NONE"]
    """
    
    user_prompt = query
    # TODO: Implement the routing agent

    # 1. Use an LLM to analyze the query and determine the correct task type
    # 2. Route the query to the appropriate agent
    # 3. Return the results from the chosen agent
    return call_openai(system_prompt, user_prompt)

        
# --- Example Usage ---
if __name__ == "__main__":
    # Example queries
    queries = [
        "What are the specifications and current market trends for wireless earbuds?",
        "What do customers think about our premium coffee brand?",
        "What should be the optimal price for our new organic skincare line?"
    ]
    
    product_data = customer_data = pricing_strategy =""
    # Process each query
    for query in queries:
        print(f"\nQuery: {query}")
        print("\nProcessing...")
        
       
        if routing_agent(query) == "PRODUCT_AGENT":
            product_data = product_researcher_agent(query)
            print("-----PRODUCT DATA-------")
            print (product_data)
        elif routing_agent(query)=="CUSTOMER_AGENT" :
            customer_data = customer_analyzer_agent(query)
            print("-----CUSTOMER DATA-------")
            print (customer_data)
        elif routing_agent(query) =="PRICING_AGENT" :
            pricing_strategy = pricing_strategist_agent(query, product_data=product_data, customer_data=customer_data)
            print("-----PRICING STRATEGY-------")
            print(pricing_strategy)
        else:
            print("No appropriate agent found for the query!")
        
        # TODO: Use the routing agent to process the query
        # Print the results