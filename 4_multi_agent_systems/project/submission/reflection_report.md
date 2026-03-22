# Beaver's Choice Paper Company: Final Project Reflection

## 1. Introduction
This report presents the design, implementation, evaluation, and reflection for the Beaver's Choice Paper Company multi-agent system project. The goal of the project was to build an agent-based workflow that could process customer paper-supply inquiries, assess inventory availability, generate intelligent quotes, and finalize sales transactions while respecting delivery constraints.

The final system was implemented in a single Python file, `Beaver paper_submission.py`, using the **pydantic-ai** framework. The solution uses a modular agent architecture with a central orchestrator and four worker agents. Together, these agents support end-to-end handling of customer requests using the helper functions and SQLite database provided in the starter code.

---

## 2. System Architecture and Design
The final system uses a **five-agent architecture**.

- **Orchestrator Agent**
- **Request Parser Agent**
- **Inventory Agent**
- **Quote Agent**
- **Fulfillment Agent**

The architecture diagram for the project is as follows:

- ![alt text](image.png)

This diagram documents the interaction flow between the user request, orchestration layer, worker agents, and the database.

### 2.1. Agent Workflow
1. **Customer Inquiry Intake**  
   A text-based request is passed into the system together with metadata such as job type, event type, order size, and request date.

2. **Request Parsing**  
   The Request Parser Agent extracts structured order items, quantities, and the requested delivery date from free-form customer text.

3. **Inventory Analysis**  
   The Inventory Agent checks current stock levels, computes any shortfall, estimates supplier restock dates, and decides whether an item can be fulfilled from stock, fulfilled through restocking, or rejected because it cannot meet the delivery deadline.

4. **Quote Generation**  
   The Quote Agent calculates a quote using the product catalog, prior quote history, bulk discount rules, loyalty discount rules, and a 5% sales commission. If an order cannot be fulfilled, the quote stage returns a clear explanation instead of a sale amount.

5. **Order Fulfillment**  
   If the order is fulfillable, the Fulfillment Agent creates stock-order transactions for required shortfalls and then records the sales transactions. If the order cannot be fulfilled, no transaction is created.

6. **Final Response**  
   The Orchestrator Agent packages the final result, including quote amount, explanation, parsed items, inventory decision, and fulfillment status.

### 2.2. Agent Roles
| Agent | Role & Responsibilities |
|-------|--------------------------|
| **Orchestrator Agent** | Coordinates the workflow and combines outputs from all worker agents into one final response. |
| **Request Parser Agent** | Converts free-form customer text into structured order items and delivery constraints. |
| **Inventory Agent** | Checks stock availability, computes shortfalls, and evaluates whether restocking can meet the requested delivery date. |
| **Quote Agent** | Builds the quote amount and explanation using base prices, quote history, discounts, and sales commission. |
| **Fulfillment Agent** | Records stock-order and sales transactions when an order is approved for fulfillment. |

### 2.3. Design Decisions
Several implementation decisions improved reliability compared with a fully prompt-driven pipeline:

- The parser remains model-driven because extracting items from messy customer text is a natural language task.
- Inventory, quote, and fulfillment logic were made more deterministic by using Python functions for core decision-making.
- The orchestrator still defines the workflow, but the most fragile JSON-heavy substeps were moved out of repeated agent-to-agent LLM handoffs.
- The system uses the starter database and helper functions directly for inventory, supplier date estimation, cash tracking, quote history, and transaction creation.

This hybrid approach preserved the multi-agent design while improving stability during evaluation.

---

## 3. Evaluation and Performance
The system was evaluated using `quote_requests_sample.csv`, and results were recorded in `test_results.csv`.

### 3.1. Evaluation Summary
The final evaluation file contains **20 test requests**.

- **Fulfilled requests:** 9
- **Rejected / cannot fulfill:** 11
- **Positive quote totals:** 9
- **Rejected quotes (`-1.0` total):** 11
- **Final cash balance:** 45719.22
- **Final inventory value:** 4342.35

Examples of fulfilled cases include:

- Request 1: office manager / ceremony
- Request 4: non-profit director / reception
- Request 5: school teacher / party
- Request 7: business owner / exhibition

Examples of rejected cases include:

- Request 2: item not offered (`balloons`)
- Request 3: unavailable size requirement (`A3 paper`)
- Requests 14 to 19: insufficient stock and restock dates that exceed requested delivery deadlines

### 3.2. Strengths
- **Clear task separation**: The system separates parsing, inventory reasoning, pricing, and fulfillment into distinct roles, which makes the workflow easier to understand and explain.
- **Correct delivery constraint handling**: Orders are rejected when required restocking cannot arrive before the requested delivery date.
- **Inventory-aware fulfillment**: When stock is available or can be replenished in time, the system records transactions and updates financial state through the database.
- **Use of historical context**: The system uses `search_quote_history()` to identify repeat-order patterns and support a loyalty discount mechanism.
- **Practical pricing behavior**: Quotes include controlled bulk discounting, loyalty discounting, and a 5% sales commission in the final amount.

### 3.3. Areas for Improvement
1. **Catalog matching quality**  
   Some customer requests include sizes or product variants that are not present in the catalog, such as A3 paper or biodegradable variants. The current matching logic may map these requests to the closest available product, which is practical but not always semantically exact.

2. **All-or-nothing fulfillment policy**  
   The system currently rejects the full order if any required item cannot be delivered in time. In some business settings, partial fulfillment with customer approval would be preferable.

3. **User-facing quote consistency**  
   Some quote explanations are polished and concise, while others are more mechanical. A more standardized response template would improve consistency.

4. **Prompt dependence in request parsing**  
   The parser is still LLM-driven, which means some outputs can vary between runs. While much more stable than before, it is still less deterministic than a rules-first extraction pipeline.

---

### 3.4. Bugs and Debugging Lessons
During development and evaluation, several issues emerged that helped refine the final system:

#### 1. Async Script Execution Issue
The script originally used top-level async execution patterns that were not valid in a standard Python script context. This prevented normal execution and had to be refactored so the testing harness ran properly.

#### 2. Spyder / Running Event Loop Issue
Testing in Spyder exposed the common `asyncio.run()` inside an existing event loop problem. This clarified that the script runs more reliably from the terminal environment using the project conda environment.

#### 3. Fragile JSON Handoffs Between Agents
One of the most important issues appeared during longer evaluation runs. The orchestrator passed large JSON blobs to worker agents through prompt text, and some requests caused malformed tool arguments. This produced intermittent JSON decoding failures, especially on more complex requests such as Request 17.

To fix this:

- the orchestrator kept the LLM-based Request Parser Agent
- inventory, quote, and fulfillment logic were executed through deterministic Python functions
- this removed the most fragile JSON-through-prompt agent handoff pattern

This change significantly improved runtime stability and made debugging easier.

#### 4. Price Lookup Gaps
Some restocked items were not present in the seeded initial inventory table, which initially caused incorrect `$0.00` pricing. A fallback lookup against the full `paper_supplies` catalog was added to correct this.

These debugging steps reinforced the importance of:

- consistent schemas between system components
- minimizing unnecessary LLM hops for structured data transfer
- testing both isolated requests and long sequential evaluation runs

---

## 4. Suggestions for Further Improvement
The current solution meets the core project goals, but several improvements would strengthen it further:

1. **Introduce a stronger product-normalization layer**  
   A rules-based or embedding-based catalog matching module could improve handling of size variants, synonyms, and descriptive modifiers such as “biodegradable,” “A3,” or “heavyweight.”

2. **Support partial-fulfillment negotiation**  
   Instead of rejecting an entire order when one line item fails, the system could return structured alternatives such as:
   - fulfill available items now
   - delay only blocked items
   - offer substitute products

3. **Add a dedicated evaluation summary script**  
   A small reporting utility could automatically summarize how many requests were fulfilled, how many were rejected, and why, making it easier to produce repeatable evaluation reports.

4. **Add explicit cash feasibility checks before restocking fulfillment**  
   The starter code includes financial helpers, and future versions could incorporate a more explicit financial approval rule before creating replenishment orders.


---

## 5. Conclusion
This project produced a working multi-agent system for Beaver's Choice Paper Company that can:

- interpret customer order requests from free-form text
- assess inventory and supplier timing constraints
- generate discounted, commission-inclusive quotes
- finalize transactions for fulfillable orders
- reject infeasible orders with clear explanations

The final solution balances LLM flexibility with deterministic business logic. The architecture remains clearly multi-agent, but the most error-prone structured reasoning steps were moved into direct Python execution for greater stability. Evaluation results show that the system successfully fulfilled a substantial subset of the sample requests while correctly rejecting orders that violated stock or delivery constraints.

Overall, the project demonstrates how a compact multi-agent system can support realistic business workflows involving quoting, inventory management, and order processing, while still leaving room for future improvements in product matching, negotiation, and reporting quality.

---
