import Epoch
/-!
Reviewer scratch file (lens l1). Not part of the target repository.
Reads lines "start period initial rate last h" from stdin and prints
`Epoch.bound` for each, so the Lean definition can be compared with
`Epoch.ceiling` in bip-XXXX/epoch.py on the same inputs.
-/
open Epoch

def parseLine (line : String) : Option (Nat × Nat × Nat × Nat × Nat × Nat) :=
  match (line.splitOn " ").filterMap String.toNat? with
  | [a, b, c, d, e, f] => some (a, b, c, d, e, f)
  | _ => none

partial def loop (stdin : IO.FS.Stream) (stdout : IO.FS.Stream) : IO Unit := do
  let line ← stdin.getLine
  if line.isEmpty then
    return ()
  match parseLine (String.ofList (line.toList.filter (fun c => c.isDigit || c == ' '))) with
  | some (start, period, initial, rate, last, h) =>
    if hp : 0 < period then
      let s : Schedule := ⟨start, period, initial, rate, last, hp⟩
      stdout.putStrLn (toString (bound s h))
    else
      stdout.putStrLn "period0"
  | none => stdout.putStrLn "parse-error"
  loop stdin stdout

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
