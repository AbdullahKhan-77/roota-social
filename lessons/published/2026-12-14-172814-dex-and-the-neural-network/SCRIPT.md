# Dex and the Neural Network
*ai · What a neural network actually computes*

### The problem

**1.** Dex is building an image classifier to identify his cat, Mochi. He tries a simple threshold on the pixel values, but it's not working.
<sub>scene  {"set": "office"}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>
<sub>screen  {"name": "main", "lines": ["# Too simple!", "if average_pixel > 128:", "  return 'cat'", "else:", "  return 'dog'"], "tone": "code"}</sub>
<sub>shot  {"type": "wide", "move": "push"}</sub>

**2.** The classifier is completely failing to distinguish Mochi from other objects.
<sub>pop  {"text": "Wrong result", "tone": "bad", "when": "failing."}</sub>

**3.** Ben walks over, looking at the low accuracy rates on the screen.
<sub>cast  {"who": "ben", "at": "door", "face": "dex"}</sub>
<sub>walk  {"who": "ben", "to": "center", "when": "Ben"}</sub>

**4.** He points out that the app misses almost every cat in the test set.
<sub>say  {"who": "ben", "text": "This app is totally wrong, Dex. Fix it.", "do": "explain", "when": "misses"}</sub>

### The idea

**5.** Maya walks over and sketches a diagram on the whiteboard.
<sub>clear all {}</sub>
<sub>cast  {"who": "maya", "at": "left", "face": "dex"}</sub>
<sub>shot  {"type": "wide", "move": "pull"}</sub>

**6.** She suggests using a neural network to capture the complex shapes of a cat.
<sub>say  {"who": "maya", "text": "Try a simple neural network.", "do": "point", "when": "network."}</sub>

**7.** Dex wonders how a series of calculations can actually learn to see.
<sub>shot  {"type": "medium", "on": "dex", "move": "push"}</sub>
<sub>say  {"who": "dex", "text": "But what is it actually computing?", "do": "think", "when": "computes."}</sub>

### How it works

**8.** A neural network is just nested linear math with activation functions.
<sub>clear all {}</sub>
<sub>graph g {"nodes": [{"id": "1", "x": 20, "y": 30}, {"id": "2", "x": 20, "y": 70}, {"id": "3", "x": 80, "y": 50}], "edges": [["1", "3", 0], ["2", "3", 0]]}</sub>

**9.** Each arrow represents a weight that scales the input signal.
<sub>visit g {"node": ["1", "3"], "when": "weight."}</sub>

**10.** We multiply the inputs by these weights to weight their importance.
<sub>formula f {"text": "z = x * w", "place": "upper", "when": "multiply"}</sub>

**11.** We add a bias term at each neuron to shift the result.
<sub>set f {"text": "z = (x * w) + b", "when": "bias"}</sub>

**12.** Then we apply an activation function, like ReLU, to create non-linearity.
<sub>set f {"text": "f(z) = max(0, z)", "when": "activation"}</sub>

**13.** This allows the network to learn complex patterns instead of just lines.
<sub>pop  {"text": "Learning", "tone": "good", "when": "patterns."}</sub>

**14.** Training is simply the process of tweaking those weights to minimize error.
<sub>set g {"nodes": [{"id": "3", "x": 80, "y": 50}], "edges": [["1", "3", 0.5], ["2", "3", 0.8]]}</sub>

### The fix

**15.** Dex replaces his logic with a Keras model.
<sub>clear all {}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>
<sub>screen  {"name": "main", "lines": ["model = Sequential([", "  Dense(16, activation='relu'),", "  Dense(1, activation='sigmoid')", "])", "model.fit(train_data)"], "tone"</sub>

**16.** The network learns the features of Mochi and accuracy spikes.
<sub>pop  {"text": "Accuracy: 98%", "tone": "good", "when": "Mochi."}</sub>

### The code

**17.** It is essentially a stack of linear operations and activations.
<sub>clear all {}</sub>
```python
# A single neuron
def neuron(x, w, b):
  return max(0, x * w + b)
```

**18.** Everything is built from this simple mathematical structure.
<sub>line code {"line": 3, "note": "the core math", "when": "structure."}</sub>
