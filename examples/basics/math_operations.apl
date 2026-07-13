⍝ Arithmetic and vector operations

a←10
b←3

⎕←'Addition: ',⍕a+b
⎕←'Subtraction: ',⍕a-b
⎕←'Multiplication: ',⍕a×b
⎕←'Division: ',⍕a÷b
⎕←'Remainder: ',⍕b|a

⍝ APL operates on whole vectors at once
v←1 2 3 4 5
⎕←'Vector: ',⍕v
⎕←'Doubled: ',⍕v×2
⎕←'Sum: ',⍕+/v
