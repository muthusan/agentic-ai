import os
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()
client = OpenAI(
    base_url = "https://openai.vocareum.com/v1",
    #api_key="voc-20861312521598744471837696bbc4c8e5255.20197599",
    api_key=os.getenv("OPENAI_API_KEY")
)

api_key=os.getenv("OPENAI_API_KEY")
client = OpenAI(
    api_key=api_key
    )
def call_openai(system_prompt, user_prompt, temperature=0, model="gpt-3.5-turbo"):
    """Simple wrapper for OpenAI API calls"""
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=temperature
    )
    return response.choices[0].message.content

    
MAX_RETRIES = 5

# Example user constraints
RECIPE_REQUEST = {
    "base_dish": "pasta",
    "constraints": [
        "gluten-free",
        "vegan",
        "under 500 calories per serving",
        "high protein (>15g per serving)",
        "no coconut",
        "taste must be rated 7/10 or higher"
    ]
}



class RecipeCreatorAgent:
    
    def create_recipe(self, recipe_request_dict, feedback=None):
        print("Creating recipe for the requested dish ...")
        system_prompt = "You are an innovative and highly skilled chef, renowned for creating delicious recipes that also \
            meet specific dietary and nutritional targets. You are good at interpreting user requests and also at refining your creations based on precise feedback."
        base_dish = recipe_request_dict["base_dish"]
        recipe_constraints = ", ".join(recipe_request_dict['constraints'])
        user_prompt = f"Dish to create: {base_dish}; recipe that meets ALL of the following constraints: {recipe_constraints}"
        
        if feedback is not None:
            user_prompt +=  f"\n\nIMPORTANT: Your previous attempt had issues. Please revise the recipe based on this specific feedback: {feedback}\nEnsure all original constraints AND this feedback are addressed."
        else:
            user_prompt += "\nThis is the first attempt."
            user_prompt += "\n\nPlease provide: a creative name for the dish, a list of ingredients (with quantities), step-by-step instructions, an estimated calorie count per serving, an estimated protein content (grams) per serving, and a short description of its taste profile."
        
        response = call_openai(system_prompt, user_prompt, temperature=0.7)
        print(response)
        return(response)
        

        
class NutritionEvaluatorAgent:
    
    def evaluate(self, recipe_details_str, original_request_dict):
        print("Evaluating if the created dish meet the dietrary restricions ...")
        system_prompt = "You are an extremely precise nutrition and dietary compliance evaluator. Your role is to meticulously assess a given recipe against a specific set of user-defined constraints. For each constraint, you must clearly state if it 'PASSED' or 'FAILED'. If a constraint FAILED, you must provide a concise reason and a actionable suggestion for improvement. You also need to provide an overall taste rating based on the recipe description."
        
        user_prompt = f"Please evaluate the RECIPE above against EACH of the following constraints from the original. Evaluate the receipie against the constraints carefully and double check your evaluation before finalizing.  REQUEST: \
            Original Request Constraints: {', '.join(original_request_dict['constraints'])} \
For each constraint, state the constraint verbatim, then write 'PASSED' or 'FAILED'. \
If 'FAILED', provide a brief reason and a specific suggestion for fixing it.\
Make sure you double check your evaluation before deciding 'PASSED' or 'FAILED'\
Example for one constraint: \
'gluten-free: PASSED'\
'under 500 calories per serving: FAILED - Estimated 650 calories. Suggest reducing oil by half.'\
After evaluating all constraints, provide a line with 'Taste Rating: [N]/10' based on the recipe description (where N is a number).\
Finally, on a new line, write 'Overall Status: PASSED' if ALL constraints are met (including taste rating of 7 or higher for the constraint 'taste must be rated 7/10 or higher') OR 'Overall Status: FAILED' if ANY constraint is not met.\
"
      
        response = call_openai(system_prompt, user_prompt, temperature=0)
        print("LLM recipe evaluator response ....")
        print(response)
              
        return(response)
    
def optimize_recipe():
    current_feedback = None
    recipe_agent = RecipeCreatorAgent()
    nutri_eval_agent = NutritionEvaluatorAgent()
    for attempt in range(MAX_RETRIES):
        print(f"\n--- Attempt {attempt + 1} of {MAX_RETRIES} ---")
        current_recipe_str = recipe_agent.create_recipe(RECIPE_REQUEST, current_feedback)
        print(f"💡 Chef Proposed:\n{current_recipe_str}")
        evaluation_str = nutri_eval_agent.evaluate(current_recipe_str, RECIPE_REQUEST)
        print(f"🧐 Critic's Evaluation:\n{evaluation_str}")
        if "overall status: passed" in evaluation_str.lower():
            print("\n✅ Recipe Approved by Evaluator!")
            return current_recipe_str, evaluation_str, attempt + 1 # Return success
        else:
            current_feedback = evaluation_str
            print("Recipe needs revision. Relaying feedback to Chef...")
    print(f"\n❌ Failed to meet all constraints after {MAX_RETRIES} attempts.")
    return current_recipe_str, evaluation_str, MAX_RETRIES

if __name__ == "__main__":
    print("Starting AI Recipe Optimizer Workflow...")
    optimize_recipe()
    
 
    
        
       