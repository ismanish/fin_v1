  Quick Start                                                                                                        
                                                                                                                     
  # Backend                                                                                                          
  cd backend                                                                                                         
  pip install -r requirements.txt                                                                                    
  playwright install chromium                                                                                        
  uvicorn app.main:app --reload --port 8000                                                                          
                                                                                                                     
  # Frontend (separate terminal)                                                                                     
  cd frontend                                                                                                        
  npm install                                                                                                        
  npm run dev                                                                                                        
                                                                                                                     
  Then open http://localhost:5173, enter a ticker, and watch the pipeline run. 