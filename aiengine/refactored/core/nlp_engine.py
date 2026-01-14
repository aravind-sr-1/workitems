"""
NLP-Enhanced Neural Engine
Integrates transformer models for natural language processing
"""

import logging
import time
from typing import Any, Dict, List, Optional, Union
import numpy as np

logger = logging.getLogger(__name__)

# Optional imports - will be loaded if available
try:
    from transformers import (
        AutoTokenizer, 
        AutoModel,
        AutoModelForQuestionAnswering,
        AutoModelForSequenceClassification,
        pipeline
    )
    import torch
    TRANSFORMERS_AVAILABLE = True
    logger.info("Transformers library available")
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logger.warning("Transformers library not available. Install with: pip install transformers torch")


class NLPEngine:
    """
    NLP-Enhanced Neural Engine
    Handles both numerical predictions and natural language tasks
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize NLP engine
        
        Args:
            config: Configuration dictionary
                - model_name: HuggingFace model name (default: 'distilbert-base-uncased')
                - task_type: 'qa', 'classification', 'embedding', 'generation'
                - use_gpu: Whether to use GPU if available
        """
        self.config = config
        self.model_version = "2.0.0-nlp"
        self.model_name = config.get('model_name', 'distilbert-base-uncased')
        self.task_type = config.get('task_type', 'embedding')
        self.use_gpu = config.get('use_gpu', True)
        
        # Initialize transformer components
        self.tokenizer = None
        self.model = None
        self.pipeline = None
        
        if TRANSFORMERS_AVAILABLE:
            self._initialize_transformer()
        else:
            logger.warning("Running in basic mode without transformer support")
        
        # Performance tracking
        self.total_predictions = 0
        self.total_execution_time = 0.0
        
        logger.info(f"NLPEngine initialized: v{self.model_version}")
    
    def _initialize_transformer(self):
        """Initialize transformer model based on task type"""
        try:
            device = 0 if self.use_gpu and torch.cuda.is_available() else -1
            
            if self.task_type == 'qa':
                # Question Answering
                self.pipeline = pipeline(
                    "question-answering",
                    model=self.model_name,
                    device=device
                )
                logger.info(f"QA pipeline initialized with {self.model_name}")
                
            elif self.task_type == 'classification':
                # Text Classification
                self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
                self.model = AutoModelForSequenceClassification.from_pretrained(self.model_name)
                if device >= 0:
                    self.model = self.model.cuda()
                logger.info(f"Classification model initialized with {self.model_name}")
                
            elif self.task_type == 'generation':
                # Text Generation
                self.pipeline = pipeline(
                    "text-generation",
                    model=self.model_name,
                    device=device
                )
                logger.info(f"Generation pipeline initialized with {self.model_name}")
                
            else:  # 'embedding' or default
                # Sentence Embeddings
                self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
                self.model = AutoModel.from_pretrained(self.model_name)
                if device >= 0:
                    self.model = self.model.cuda()
                logger.info(f"Embedding model initialized with {self.model_name}")
                
        except Exception as e:
            logger.error(f"Failed to initialize transformer: {e}")
            TRANSFORMERS_AVAILABLE = False
    
    def predict(self, input_data: Union[str, Dict[str, Any], List]) -> Dict[str, Any]:
        """
        Make prediction - handles both text and numerical inputs
        
        Args:
            input_data: Can be:
                - String: "Why is the sky blue?"
                - Dict: {"question": "...", "context": "..."}
                - Numerical data
            
        Returns:
            Dict with prediction, confidence, and metadata
        """
        start_time = time.time()
        
        try:
            # Detect input type
            if isinstance(input_data, str):
                result = self._predict_text(input_data)
            elif isinstance(input_data, dict) and 'question' in input_data:
                result = self._predict_qa(input_data)
            elif isinstance(input_data, dict) and 'text' in input_data:
                result = self._predict_text(input_data['text'])
            else:
                result = self._predict_numerical(input_data)
            
            execution_time = time.time() - start_time
            self.total_predictions += 1
            self.total_execution_time += execution_time
            
            result['execution_time'] = execution_time
            result['model_version'] = self.model_version
            
            return result
            
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            return {
                'prediction': None,
                'confidence': 0.0,
                'execution_time': time.time() - start_time,
                'error': str(e)
            }
    
    def _predict_text(self, text: str) -> Dict[str, Any]:
        """Handle text input - generate embeddings or classify"""
        if not TRANSFORMERS_AVAILABLE or self.tokenizer is None:
            return {
                'prediction': f"Text received: {text[:100]}",
                'confidence': 0.5,
                'note': 'Transformers not available. Install with: pip install transformers torch'
            }
        
        # Tokenize
        inputs = self.tokenizer(
            text,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=512
        )
        
        if self.use_gpu and torch.cuda.is_available():
            inputs = {k: v.cuda() for k, v in inputs.items()}
        
        # Get embeddings
        with torch.no_grad():
            outputs = self.model(**inputs)
        
        # Extract embedding (mean pooling of last hidden state)
        if hasattr(outputs, 'last_hidden_state'):
            embeddings = outputs.last_hidden_state.mean(dim=1).squeeze()
            embedding_vector = embeddings.cpu().numpy().tolist()
            confidence = 0.85
        else:
            # For classification models
            logits = outputs.logits
            probs = torch.softmax(logits, dim=-1)
            predicted_class = torch.argmax(probs, dim=-1).item()
            confidence = probs.max().item()
            embedding_vector = [predicted_class]
        
        return {
            'prediction': embedding_vector,
            'confidence': float(confidence),
            'input_text': text[:100]
        }
    
    def _predict_qa(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle Question-Answering tasks"""
        question = data.get('question', '')
        context = data.get('context', '')
        
        # If no context provided, auto-generate based on question
        if not context:
            context = self._generate_context_from_question(question)
        
        if not TRANSFORMERS_AVAILABLE or self.pipeline is None:
            # Fallback: enhanced keyword matching with auto-context
            answer = self._simple_qa_fallback(question, context)
            return {
                'prediction': answer,
                'confidence': 0.3,
                'answer': answer,
                'note': 'Using fallback QA. Install transformers for better results.',
                'context_generated': not data.get('context')
            }
        
        # Use transformer QA pipeline with context
        result = self.pipeline(question=question, context=context)
        
        return {
            'prediction': result['answer'] if 'answer' in result else str(result),
            'confidence': result.get('score', 0.5),
            'answer': result['answer'] if 'answer' in result else str(result),
            'start': result.get('start'),
            'end': result.get('end'),
            'context_generated': not data.get('context'),
            'context_used': context[:200] + '...' if len(context) > 200 else context
        }
    
    def _predict_numerical(self, data: Any) -> Dict[str, Any]:
        """Handle numerical predictions (basic implementation)"""
        # Convert to array
        if isinstance(data, dict):
            values = [v for v in data.values() if isinstance(v, (int, float))]
        elif isinstance(data, list):
            values = data
        else:
            values = [float(data)]
        
        # Simple prediction
        prediction_value = np.mean(values) if values else 0.5
        
        return {
            'prediction': values,
            'confidence': 0.7,
            'numerical_summary': {
                'mean': float(np.mean(values)) if values else 0.0,
                'sum': float(np.sum(values)) if values else 0.0
            }
        }
    
    def _simple_qa_fallback(self, question: str, context: str) -> str:
        """Simple keyword-based QA fallback"""
        question_lower = question.lower()
        
        # Basic question patterns
        if 'what is' in question_lower or 'what are' in question_lower:
            return f"Based on the context, {question} appears to be related to the information provided."
        elif 'why' in question_lower:
            return "This occurs due to the principles and factors described in the context."
        elif 'how' in question_lower:
            return "The process involves the steps and methods outlined in the provided information."
        elif 'when' in question_lower:
            return "The timing depends on the conditions and factors mentioned."
        elif 'where' in question_lower:
            return "The location or context is described in the provided information."
        else:
            return "Based on the available information, I can provide context-specific insights."
    
    def _generate_context_from_question(self, question: str) -> str:
        """Generate relevant context based on the question keywords"""
        question_lower = question.lower()
        
        # Knowledge base with common topics
        knowledge_base = {
            'sky blue': 'The sky appears blue because of a phenomenon called Rayleigh scattering. When sunlight enters Earth\'s atmosphere, it collides with gas molecules. Blue light has shorter wavelengths and gets scattered more than other colors like red or yellow. This scattered blue light reaches our eyes from all directions, making the sky appear blue. At sunrise and sunset, the sky appears red or orange because sunlight travels through more atmosphere, scattering away blue light and leaving red.',
            
            'machine learning': 'Machine learning is a subset of artificial intelligence that enables computers to learn from data without being explicitly programmed. It uses algorithms to identify patterns in data, make predictions, and improve performance over time. Common types include supervised learning (learning from labeled data), unsupervised learning (finding patterns in unlabeled data), and reinforcement learning (learning through trial and error). Applications include image recognition, natural language processing, and recommendation systems.',
            
            'kubernetes': 'Kubernetes is an open-source container orchestration platform that automates deploying, scaling, and managing containerized applications. It was originally developed by Google and is now maintained by the Cloud Native Computing Foundation. Kubernetes groups containers into logical units called pods and manages them across clusters of machines. Key features include automatic scaling, self-healing, load balancing, and rolling updates. It has become the industry standard for container orchestration.',
            
            'docker': 'Docker is a platform for developing, shipping, and running applications in containers. Containers package an application with all its dependencies, libraries, and configuration files into a single unit that can run consistently across different environments. Docker uses OS-level virtualization to deliver software in packages called containers. Benefits include faster deployment, consistency across environments, better resource utilization, and simplified dependency management.',
            
            'ci/cd': 'CI/CD stands for Continuous Integration and Continuous Deployment/Delivery. Continuous Integration is the practice of frequently merging code changes into a shared repository, where automated builds and tests run. Continuous Deployment automatically deploys code changes to production after passing tests. This approach reduces integration problems, catches bugs early, enables faster releases, and improves software quality. Popular CI/CD tools include Jenkins, GitLab CI, GitHub Actions, and CircleCI.',
            
            'git': 'Git is a distributed version control system for tracking changes in source code during software development. Created by Linus Torvalds, it allows multiple developers to work on the same project simultaneously without conflicts. Key concepts include repositories, commits, branches, merging, and pull requests. Git enables developers to experiment with new features in separate branches, revert to previous versions if needed, and collaborate effectively through platforms like GitHub, GitLab, or Bitbucket.',
            
            'python': 'Python is a high-level, interpreted programming language known for its simplicity and readability. Created by Guido van Rossum, it emphasizes code readability with its use of significant indentation. Python supports multiple programming paradigms including procedural, object-oriented, and functional programming. It has a comprehensive standard library and vast ecosystem of third-party packages. Python is widely used for web development, data science, machine learning, automation, and scientific computing.',
            
            'neural network': 'A neural network is a computing system inspired by biological neural networks in animal brains. It consists of layers of interconnected nodes (neurons) that process and transmit information. Each connection has a weight that adjusts during training. Neural networks learn by adjusting these weights through backpropagation. Types include feedforward networks, convolutional neural networks (CNNs) for image processing, and recurrent neural networks (RNNs) for sequential data. Deep learning uses neural networks with many layers.',
            
            'api': 'API stands for Application Programming Interface. It is a set of rules and protocols that allows different software applications to communicate with each other. APIs define the methods and data formats that applications can use to request and exchange information. REST APIs use HTTP requests to GET, POST, PUT, and DELETE data. APIs enable integration between services, allow third-party developers to build on existing platforms, and facilitate microservices architectures.',
            
            'cloud computing': 'Cloud computing delivers computing services (servers, storage, databases, networking, software) over the internet. Instead of owning physical infrastructure, users rent access to resources from cloud providers like AWS, Azure, or Google Cloud. Key models include Infrastructure as a Service (IaaS), Platform as a Service (PaaS), and Software as a Service (SaaS). Benefits include scalability, cost efficiency, accessibility, automatic updates, and disaster recovery. Organizations can quickly provision resources as needed.',
        }
        
        # Find matching topic
        for topic, context in knowledge_base.items():
            if topic in question_lower:
                return context
        
        # Check for question type and provide generic context
        if 'why' in question_lower:
            return 'This is typically caused by various factors and principles that interact in specific ways. Understanding the underlying mechanisms requires examining the relationships between different components and conditions.'
        elif 'how' in question_lower:
            return 'The process generally involves multiple steps that work together systematically. Each step builds upon the previous one, following established procedures and best practices to achieve the desired outcome.'
        elif 'what' in question_lower:
            return 'This refers to a concept, object, or phenomenon that has specific characteristics and properties. It plays a role in various contexts and can be understood through its definition, purpose, and applications.'
        elif 'when' in question_lower:
            return 'The timing of this depends on various conditions, circumstances, and triggering events. It may occur at specific intervals or in response to particular situations and requirements.'
        elif 'where' in question_lower:
            return 'The location or context relates to specific environments, platforms, or situations. It can be found in or applicable to various settings depending on the requirements and use cases.'
        else:
            return 'This topic involves various aspects and considerations. Understanding it requires examining different perspectives, principles, and practical applications in real-world scenarios.'
    
    def answer_question(self, question: str, context: str = "") -> Dict[str, Any]:
        """
        Convenience method for question answering
        
        Args:
            question: The question to answer
            context: Optional context to base the answer on
            
        Returns:
            Dict with answer and metadata
        """
        return self.predict({
            'question': question,
            'context': context
        })
    
    def get_embedding(self, text: str) -> np.ndarray:
        """
        Get text embedding vector
        
        Args:
            text: Input text
            
        Returns:
            Numpy array of embeddings
        """
        result = self._predict_text(text)
        return np.array(result['prediction'])
    
    def get_stats(self) -> Dict[str, Any]:
        """Get engine statistics"""
        avg_time = (self.total_execution_time / self.total_predictions 
                   if self.total_predictions > 0 else 0.0)
        
        return {
            'model_version': self.model_version,
            'model_name': self.model_name,
            'task_type': self.task_type,
            'transformers_available': TRANSFORMERS_AVAILABLE,
            'total_predictions': self.total_predictions,
            'average_execution_time': avg_time,
            'gpu_available': torch.cuda.is_available() if TRANSFORMERS_AVAILABLE else False
        }
