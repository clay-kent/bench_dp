{-# LANGUAGE BangPatterns #-}

import Control.Monad (forM, forM_, when)
import Control.Monad.ST (ST, runST)
import Data.Array.ST (STUArray, newArray, readArray, writeArray)
import Data.Array.IArray (elems)
import Data.Array.Unboxed (UArray, (!), listArray, (//))
import Data.List (sort)
import qualified Data.IntSet as IntSet
import qualified Data.Map.Strict as Map
import System.CPUTime (getCPUTime)
import Text.Printf (printf)

type Values = UArray Int Int

solveTT :: Int -> Int -> Values -> Bool
solveTT n target values = fst (f n target Map.empty)
  where
    f i remaining memo
      | remaining < 0 = (False, memo)
      | remaining == 0 = (True, memo)
      | i == 0 = (False, memo)
      | otherwise =
          case Map.lookup (i, remaining) memo of
            Just result -> (result, memo)
            Nothing ->
              let (included, memo1) = f (i - 1) (remaining - values ! (i - 1)) memo
               in if included
                    then (True, Map.insert (i, remaining) True memo1)
                    else
                      let (result, memo2) = f (i - 1) remaining memo1
                       in (result, Map.insert (i, remaining) result memo2)

solveBT :: Int -> Int -> Values -> Bool
solveBT _ target values = go (IntSet.singleton 0) (elems values)
  where
    go reachable [] = IntSet.member target reachable
    go reachable (value : rest) =
      let added =
            IntSet.foldl'
              (\set subtotal ->
                 let next = subtotal + value
                  in if next <= target then IntSet.insert next set else set
              )
              IntSet.empty
              reachable
          nextReachable = IntSet.union reachable added
       in IntSet.member target nextReachable || go nextReachable rest

solveTB :: Int -> Int -> Values -> Bool
solveTB n target values = f n ! target
  where
    f :: Int -> UArray Int Bool
    f 0 = listArray (0, target) (True : replicate target False)
    f i =
      let previous = f (i - 1)
          value = values ! (i - 1)
          updates =
            [ (subtotal, True)
            | subtotal <- [target, target - 1 .. value]
            , previous ! (subtotal - value)
            ]
       in previous // updates

solveBB :: Int -> Int -> Values -> Bool
solveBB _ target values = runST $ do
  reachable <- newArray (0, target) False :: ST s (STUArray s Int Bool)
  writeArray reachable 0 True
  forM_ (elems values) $ \value ->
    forM_ [target, target - 1 .. value] $ \subtotal -> do
      canReach <- readArray reachable (subtotal - value)
      when canReach (writeArray reachable subtotal True)
  readArray reachable target

runSolver :: String -> Int -> Int -> Values -> Bool
runSolver "TT" = solveTT
runSolver "BT" = solveBT
runSolver "TB" = solveTB
runSolver "BB" = solveBB
runSolver _ = error "unknown algorithm"

algorithms :: [String]
algorithms = ["TT", "BT", "TB", "BB"]

benchmarkGroup :: Int -> Int -> Int -> [(Int, Values)] -> IO ()
benchmarkGroup target repeats samples cases = do
  case cases of
    [] -> pure ()
    _ -> do
      let n = fst (head cases)
      forM_ cases $ \(caseN, values) -> do
        when (caseN /= n) (error "mixed N values in benchmark group")
        forM_ algorithms $ \name ->
          when (runSolver name n target values /= solveBB n target values) $
            error ("Correctness mismatch at N=" ++ show n ++ " for " ++ name)
      measurements <- forM [0 .. samples - 1] $ \sample ->
        forM [0 .. length algorithms - 1] $ \offset -> do
          let name = algorithms !! ((sample + offset) `mod` length algorithms)
          elapsed <- timeAlgorithm target repeats cases name
          pure (name, elapsed)
      let medianFor name =
            median
              [ elapsed
              | batch <- measurements
              , (measuredName, elapsed) <- batch
              , measuredName == name
              ]
      printf "%d %.9g %.9g %.9g %.9g\n" n
        (medianFor "TT") (medianFor "BT") (medianFor "TB") (medianFor "BB")

timeAlgorithm :: Int -> Int -> [(Int, Values)] -> String -> IO Double
timeAlgorithm target repeats cases name = do
  start <- getCPUTime
  forM_ cases $ \(caseN, values) ->
    forM_ [1 .. repeats] $ \_ -> do
      let !answer = runSolver name caseN target values
      answer `seq` pure ()
  end <- getCPUTime
  pure (fromIntegral (end - start) / 1.0e12 / fromIntegral (length cases * repeats))

median :: [Double] -> Double
median values =
  let ordered = sort values
      count = length ordered
      middle = count `div` 2
   in if even count
        then (ordered !! (middle - 1) + ordered !! middle) / 2
        else ordered !! middle

main :: IO ()
main = do
  input <- getContents
  case lines input of
    header : rows ->
      case map read (words header) of
        [target, repeats, samples, caseCount] ->
          let cases = map parseCase (take caseCount rows)
           in forM_ (groupByN cases) (benchmarkGroup target repeats samples)
        _ -> ioError (userError "expected target, repeats, and case count")
    [] -> ioError (userError "expected benchmark input")
  where
    parseCase :: String -> (Int, Values)
    parseCase line =
      case map read (words line) of
        n : values -> (n, listArray (0, n - 1) values)
        _ -> error "invalid test case"
    groupByN :: [(Int, Values)] -> [[(Int, Values)]]
    groupByN [] = []
    groupByN (first@(n, _) : rest) =
      let (same, remaining) = span ((== n) . fst) (first : rest)
       in same : groupByN remaining
