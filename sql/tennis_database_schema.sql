-- Tennis Match Prediction and Analytics
-- Original MySQL table definitions, ordered by foreign-key dependencies.
CREATE DATABASE IF NOT EXISTS `TennisDB` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE `TennisDB`;

CREATE TABLE `Player` (
  `PlayerID` int NOT NULL,
  `PlayerName` varchar(150) NOT NULL,
  `Hand` varchar(5) DEFAULT NULL,
  `Height` decimal(5,1) DEFAULT NULL,
  `Nationality` varchar(10) DEFAULT NULL,
  PRIMARY KEY (`PlayerID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `Tournament` (
  `TournamentID` varchar(100) NOT NULL,
  `TournamentName` varchar(150) NOT NULL,
  `Surface` varchar(30) DEFAULT NULL,
  `TournamentLevel` varchar(10) DEFAULT NULL,
  `StartDate` date DEFAULT NULL,
  PRIMARY KEY (`TournamentID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `Match` (
  `MatchID` int NOT NULL,
  `TournamentID` varchar(100) NOT NULL,
  `WinnerID` int NOT NULL,
  `LoserID` int NOT NULL,
  `TournamentStartDate` date DEFAULT NULL,
  `Round` varchar(20) DEFAULT NULL,
  `Score` varchar(150) DEFAULT NULL,
  `BestOf` int DEFAULT NULL,
  `Minutes` int DEFAULT NULL,
  PRIMARY KEY (`MatchID`),
  KEY `WinnerID` (`WinnerID`),
  KEY `LoserID` (`LoserID`),
  KEY `match_ibfk_1` (`TournamentID`),
  CONSTRAINT `match_ibfk_1` FOREIGN KEY (`TournamentID`) REFERENCES `Tournament` (`TournamentID`),
  CONSTRAINT `match_ibfk_2` FOREIGN KEY (`WinnerID`) REFERENCES `Player` (`PlayerID`),
  CONSTRAINT `match_ibfk_3` FOREIGN KEY (`LoserID`) REFERENCES `Player` (`PlayerID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `MatchStats` (
  `MatchStatsID` int NOT NULL,
  `MatchID` int NOT NULL,
  `PlayerID` int NOT NULL,
  `Aces` int DEFAULT NULL,
  `DoubleFaults` int DEFAULT NULL,
  `ServePoints` int DEFAULT NULL,
  `FirstServesIn` int DEFAULT NULL,
  `FirstServePointsWon` int DEFAULT NULL,
  `SecondServePointsWon` int DEFAULT NULL,
  `BreakPointsSaved` int DEFAULT NULL,
  `BreakPointsFaced` int DEFAULT NULL,
  PRIMARY KEY (`MatchStatsID`),
  UNIQUE KEY `MatchID` (`MatchID`,`PlayerID`),
  KEY `PlayerID` (`PlayerID`),
  CONSTRAINT `matchstats_ibfk_1` FOREIGN KEY (`MatchID`) REFERENCES `Match` (`MatchID`),
  CONSTRAINT `matchstats_ibfk_2` FOREIGN KEY (`PlayerID`) REFERENCES `Player` (`PlayerID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
