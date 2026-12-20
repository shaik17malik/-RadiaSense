# Viva questions

**Q1. What is RadiaSense?**  
An educational full-stack AI app that analyses uploaded chest X-rays and brain MRI, explains predictions with Grad-CAM and drafts reports for human review.

**Q2. Is it a diagnostic tool?**  
No. It is a research prototype, not clinically validated or approved.

**Q3. What is a CNN?**  
A neural network using convolution filters to learn visual patterns.

**Q4. Why ResNet50 and VGG16?**  
Both are standard ImageNet CNNs that transfer well; ResNet uses skip connections, VGG is a plain deep stack.

**Q5. What is transfer learning?**  
Reusing weights learned on a large dataset and fine-tuning on a smaller medical dataset.

**Q6. What is a Vision Transformer?**  
A model that splits an image into patches and processes them with self-attention.

**Q7. Why multi-label for chest X-ray?**  
A patient can have several findings at once; softmax would force exactly one.

**Q8. Why sigmoid and BCE?**  
Each label is an independent yes/no, so sigmoid per label with binary cross-entropy.

**Q9. How is class imbalance handled?**  
pos_weight in BCE for chest; class-weighted cross-entropy for brain.

**Q10. How are thresholds chosen?**  
Per label, on the validation split, maximising F1; never on the test set.

**Q11. What does 'uncertain' mean?**  
A score within a small band (default 0.10) of its threshold.

**Q12. What is Grad-CAM?**  
Weights the last conv feature maps by the average gradient of the class score, then ReLU and upsample.

**Q13. Which layers do you hook?**  
ResNet50 layer4[-1]; VGG16 features[28].

**Q14. Does a heatmap show the tumor?**  
No. It shows where the model's score is sensitive, not an exact boundary.

**Q15. Why no Grad-CAM for ViT?**  
ViT has no conv maps; attention rollout would be needed and is not implemented.

**Q16. Why not use ImageNet weights directly?**  
They are not medical models; the app refuses to predict without a trained checkpoint.

**Q17. How do you avoid data leakage?**  
Patient-level splits for NIH; train images duplicated in test are removed for brain data.

**Q18. What is the Dice score?**  
2|A∩B|/(|A|+|B|), overlap between predicted and true masks. Not evaluated here.

**Q19. Is segmentation implemented?**  
No; no permitted dataset provides pixel-level masks, and a thresholded Grad-CAM is not a mask.

**Q20. What is BLEU-4?**  
n-gram overlap metric for generated text; the learned report module is not implemented.

**Q21. What is BioWordVec?**  
Word embeddings trained on biomedical text, planned for the report decoder.

**Q22. How are reports generated now?**  
A template filled strictly from stored model outputs; no treatment advice.

**Q23. Who can mark a report reviewed?**  
Only a logged-in user via PATCH review; status starts as pending_review.

**Q24. How is authentication done?**  
PBKDF2-hashed passwords, JWT bearer tokens, role checks on the server.

**Q25. How is access controlled?**  
Radiologists see only their scans/reports; image endpoints check ownership; admin sees all.

**Q26. How are uploads protected?**  
Extension/size/decoding checks, PNG re-encode (strips metadata), server-generated filenames.

**Q27. What if a model file is missing?**  
HTTP 409 'model_missing' with setup steps; nothing is faked.

**Q28. Why SQLite?**  
Zero-setup local persistence for users, scans, reports and logs.

**Q29. How does the frontend reach the backend?**  
A central fetch client with bearer token, timeouts and friendly errors; base URL from VITE_API_URL.

**Q30. How is inference kept fast?**  
Models are lazy-loaded once and cached; CPU-friendly 224px input.

**Q31. Main limitations?**  
No trained models shipped, basic modality check, no segmentation/report-learning/VLM, no external validation.

**Q32. Next steps?**  
Train and evaluate, ViT attention rollout, segmentation with annotated data, Open-I report model, calibration.
