import os
from modules.scraper import get_supabase
from modules.agents.editor_agent import run_editor_agent
from modules.agents.director_agent import run_director_agent
from modules.agents.producer_agent import run_producer_agent

def process_clusters():
    print("  -> Checking Supabase for UNREAD articles...")
    try:
        supabase = get_supabase()
    except Exception as e:
        print("  -> " + str(e) + " - Skipping Brain processing.")
        return

    # Fetch UNREAD articles
    res = supabase.table('video_pipeline').select('*').eq('status', 'UNREAD').execute()
    unread_articles = res.data
    
    if not unread_articles:
        print("  -> No UNREAD articles found. Multi-Agent Brain is idling.")
        return

    # Group by category
    clusters = {}
    for a in unread_articles:
        cat = a['category']
        if cat not in clusters:
            clusters[cat] = []
        clusters[cat].append(a)

    for cat, articles in clusters.items():
        print(f"  -> Orchestrating cluster '{cat}' with {len(articles)} articles...")
        # Summarize up to 5 articles per cluster to avoid hitting token limits
        subset = articles[:5]
        
        try:
            # --- START MULTI-AGENT PIPELINE ---
            print("  --- Bắt đầu quy trình Tòa Soạn AI ---")
            
            # Step 1: Editor formats raw text into a script
            full_script = run_editor_agent(subset, cat)
            if not full_script:
                raise Exception("Editor Agent failed to generate script.")
                
            # Step 1.5: QA Agent softens sensitive words
            from modules.agents.qa_agent import run_qa_agent
            full_script = run_qa_agent(full_script)
                
            # Step 2: Director generates image prompts from the script
            visual_prompts = run_director_agent(full_script)
            
            # Step 3: Producer formats final JSON and subtitle chunks
            final_metadata = run_producer_agent(full_script, visual_prompts)
            
            if not final_metadata or "subtitle_chunks" not in final_metadata:
                raise Exception("Producer Agent failed to output valid JSON.")
                
            print("  --- Kết thúc quy trình Tòa Soạn AI thành công ---")
            # --- END MULTI-AGENT PIPELINE ---
            
            # Update the first article to PROCESSING and attach metadata
            prime_id = subset[0]['id']
            supabase.table('video_pipeline').update({
                'status': 'PROCESSING',
                'metadata': final_metadata
            }).eq('id', prime_id).execute()
            
            # Mark the rest as COMPLETED or merged so they don't get processed again
            for other_a in subset[1:]:
                supabase.table('video_pipeline').update({'status': 'COMPLETED'}).eq('id', other_a['id']).execute()
                
            print(f"  -> Successfully attached Multi-Agent script for cluster {cat}!")
            
        except Exception as e:
            print(f"  -> Orchestration Error: {e}")
