⍝ Iteration and a simple user-defined function

⍝ Count from 1 to 5
i←1
⎕←'Counting:'
:While i≤5
    ⎕←i
    i←i+1
:EndWhile

⍝ A simple dfn (direct function) that squares its argument
square←{⍵×⍵}
⎕←'Square of 7: ',⍕square 7

⍝ Read a name from the console and greet it
name←⍞
⎕←'Welcome, ',name,'!'
