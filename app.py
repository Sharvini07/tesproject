import streamlit as st
import clips
import logging

# --- 1. SETUP & LOGGING ---
logging.basicConfig(level=15, format='%(message)s')

env = clips.Environment()
router = clips.LoggingRouter()
env.add_router(router)

# --- 2. KNOWLEDGE BASE DEFINITION ---
def load_knowledge_base():
    env.clear() 

    # Template Definition 
    env.build("""
    (deftemplate material-req
        (slot cost)             ; options: low, medium, high
        (slot surface-finish)   ; options: low, medium, high 
        (slot strength)         ; options: standard, high
        (slot flexibility))     ; options: rigid, flexible
    """)

    env.build("""
    (deftemplate recommendation
        (slot material)
        (slot reason))
    """)

    # --- RULES ---

    # Rule 1: PLA
    env.build("""
    (defrule recommend-pla
        (material-req (cost low) (surface-finish medium|low) (flexibility rigid))
        =>
        (printout t ">> RULE FIRED: Recommending PLA" crlf)
        (assert (recommendation 
            (material "PLA") 
            (reason "Based on Yahya & Mansor (2023): Matches 'Low Cost' and 'Medium Surface Finish' criteria. Good for general prototyping."))))
    """)

    # Rule 2: ABS
    env.build("""
    (defrule recommend-abs
        (material-req (cost low) (surface-finish low) (strength high) (flexibility rigid))
        =>
        (printout t ">> RULE FIRED: Recommending ABS" crlf)
        (assert (recommendation 
            (material "ABS") 
            (reason "Based on Yahya & Mansor (2023): Selected for 'Low Cost' but 'High Strength' requirements. Note: Surface finish is rated 'Low' in the study."))))
    """)

    # Rule 3: ASA 
    env.build("""
    (defrule recommend-asa
        (material-req (cost medium) (surface-finish high) (flexibility rigid))
        =>
        (printout t ">> RULE FIRED: Recommending ASA" crlf)
        (assert (recommendation 
            (material "ASA") 
            (reason "Based on Yahya & Mansor (2023): The optimal choice for 'High Surface Finish' and 'Medium Cost'. Excellent weather resistance."))))
    """)

    # Rule 4: PC
    env.build("""
    (defrule recommend-pc
        (material-req (cost high) (strength high) (flexibility rigid))
        =>
        (printout t ">> RULE FIRED: Recommending PC (Polycarbonate)" crlf)
        (assert (recommendation 
            (material "PC (Polycarbonate)") 
            (reason "Based on Yahya & Mansor (2023): Matches 'High Cost' and Highest Tensile Strength parameters (>55 MPa)."))))
    """)

    # Rule 5: TPU 
    env.build("""
    (defrule recommend-tpu
        (material-req (flexibility flexible))
        =>
        (printout t ">> RULE FIRED: Recommending TPU" crlf)
        (assert (recommendation 
            (material "TPU (Flexible)") 
            (reason "Selected strictly for Flexibility requirement. (Note: Outside scope of Yahya & Mansor Table 2 rigid materials)."))))
    """)
    
    # Rule 6: Fallback
    env.build("""
    (defrule no-match
        (declare (salience -10))
        (not (recommendation))
        =>
        (printout t ">> RULE FIRED: Fallback" crlf)
        (assert (recommendation 
            (material "Review Constraints (Default: PETG/PLA)") 
            (reason "No exact match found in Yahya & Mansor (2023) dataset. Try adjusting Cost or Surface Finish."))))
    """)

# --- 3. STREAMLIT USER INTERFACE ---
st.set_page_config(page_title="Rule-Based Rebel ES", page_icon="🖨️")

st.title("🖨️ Expert System for Material Selection")
st.subheader("Group: Rule-Based Rebel")

# Sidebar for Inputs
st.sidebar.header("User Requirements")

# Inputs mapped to Table 2 of the paper
cost_input = st.sidebar.selectbox("Select Cost Budget", ["low", "medium", "high"], help="Low: ABS/PLA, Med: ASA, High: PC")
surface_input = st.sidebar.selectbox("Desired Surface Finish", ["low", "medium", "high"], help="Low: ABS, Med: PLA, High: ASA")
strength_input = st.sidebar.selectbox("Tensile Strength Requirement", ["standard", "high"], help="High strength pushes towards ABS, ASA, or PC")
flex_input = st.sidebar.selectbox("Flexibility Requirement", ["rigid", "flexible"])

# --- 4. INFERENCE EXECUTION ---

if st.button("Find Material Recommendation"):
    load_knowledge_base()
    env.reset()
    
    # Assert User Input
    fact_string = f"(material-req (cost {cost_input}) (surface-finish {surface_input}) (strength {strength_input}) (flexibility {flex_input}))"
    
    try:
        env.assert_string(fact_string)
        env.run()
        
        found_recommendation = False
        
        for fact in env.facts():
            if fact.template.name == 'recommendation':
                st.success(f"Recommended Material: **{fact['material']}**")
                st.info(f"Explanation: {fact['reason']}")
                found_recommendation = True
                
                # Dynamic Explanation
                st.markdown("---")
                st.markdown(f"**Why this result?**\nLogic based on input: Cost `{cost_input}`, Surface `{surface_input}`, Strength `{strength_input}`.")
                break
        
        if not found_recommendation:
            st.warning("No specific recommendation triggered. Please check constraints.")

    except clips.ClipsError as e:
        st.error(f"CLIPS Error: {e}")