# CV Integrity Model Selection — Phase 14F-2

## Compared components

CPU baselines included TF-IDF Logistic Regression, Linear SVM, structured Random Forest, structured Histogram Gradient Boosting and a frozen SBERT embedding classifier. The two linear lexical baselines reached 1.000 synthetic validation/challenge macro F1, which is evidence of a dataset shortcut rather than a realistic integrity result. The structured Random Forest and Histogram Gradient Boosting were lower on validation, while the frozen SBERT classifier was also affected by the synthetic task construction.

The local fine-tuned MiniLM checkpoint was selected as the research candidate because it was trainable with the existing CPU environment, preserves the verified local base model and integrates with the current NLI adapter. It is not a production selection.

The bounded pretrained comparison used the local MiniLM and `cross-encoder/nli-deberta-v3-small` checkpoints on the 32-record synthetic challenge. MiniLM macro F1 was 0.2556; DeBERTa-v3-small macro F1 was 0.4762. DeBERTa was faster for this run at 4.852 seconds versus MiniLM's 17.653 seconds, but used a larger measured RSS increase (706,449,408 bytes versus 654,626,816 bytes). Neither result qualifies an architecture for deployment.

Model sources and licenses must be rechecked when refreshing artifacts: [MiniLM NLI model card](https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768) and [DeBERTa-v3-small NLI model card](https://huggingface.co/cross-encoder/nli-deberta-v3-small). The original and alternative checkpoints remain separate from application artifacts.

## Selection rule

Use validation data for development decisions, preserve a frozen independent test/challenge set, compare contradiction precision and meaningful recall, inspect abstention and false positives, and require human-labelled evidence before making any real-world claim. The current reports therefore mark all results `synthetic_only: true` and `evaluation_eligible: false`.

