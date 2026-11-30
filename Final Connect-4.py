import numpy as np

from agents import computer_move
from game_engine import Game, apply_move, check_move, check_victory

np.set_printoptions(threshold=np.inf)


def choose_opponent(): # Lets you choose whether to play against the CPU, Player 2, or watch Easy CPU vs Hard CPU
    '''Returns 1 when playing against CPU, 2 when against player 2, 3 for Easy CPU vs Hard CPU'''
    while True: # while loop is used to keep prompting the user for an valid input
        try:
            choose_opponent = int(input("Who would you like to play against? \n 1. CPU\n 2. Player 2\n 3. Easy CPU vs Hard CPU\n"))
            if choose_opponent == 1: # Option 1 is chosen 
                print("Playing against CPU.")
                return (choose_opponent)
            elif choose_opponent == 2: #Option 2 is chosen 
                print("Playing against Player 2.")
                return (choose_opponent)
            elif choose_opponent == 3: #Option 3 is chosen
                print("Watching Easy CPU (Player 1) vs Hard CPU (Player 2).")
                return (choose_opponent)
            else:
                print("Invalid input! Please input option 1, 2, or 3.")
        except (ValueError, NameError): #prompts user to input again because previous input is invalid
            print("Invalid input! Please input option 1, 2, or 3.")
            continue


def choose_difficulty():
    while True:
        choice = input("CPU agent: 1. Random  2. Expectiminimax  3. Alpha-beta minimax  4. Pruned expectiminimax  5. Expectiminimax vs deterministic minimax\n")
        if choice in ("1", "2", "3", "4", "5"):
            return int(choice)


def boardsize(): # Lets you choose whether to use the default board size or to customize your own
    '''Returns tuple (6,7) when user chooses the default board, calls customization_row_col() when user chooses to customise'''
    while True:
        try:
            board_size = int(input("Would you like to:\n 1. Use the default board size?\n 2. Customize your own?\n"))
            if board_size==1: #default option
                print(np.zeros((6,7))) #prints board matrix
                return(6,7)
                break
            elif board_size==2: #customised option 
                return customization_row_col()
                break
            else:
                print("Invalid option! Please input option 1 or 2.")
        except (ValueError, NameError): #prompts user to input again because previous input is invalid
            print("Invalid input! Please enter an acceptable integer.")
            continue


def customization_row_col(): # Lets you customize the number of rows and columns of the board
   '''Returns dimensions of customised board as a tuple'''
   row = int(input("Please input a number greater than 4 for the no. of rows:\n"))
   col = int(input("Please input a number greater than 4 for the no. of columns:\n"))
   if row <= 4 or col <= 4: # check for the cases when a number smaller than 4 is inputted. 
       print("Both number of rows and columns must be greater than 4.")
       return customization_row_col()
   else: 
       print(np.zeros((row,col)))
       return (row,col) #return a tuple 


def connect_n(game): # Lets you set the winning condition
    '''Returns integer 4 if default is chosen, else returns user-inputted integer'''
    while True:
        try:
            connect_option = int(input("Would you like to:\n 1. Use default winning condition (i.e. 4 connected discs)?\n 2. Choose another winning condition?\n"))
            if connect_option == 1: #default option
                print("4 discs will have to be connected to win.")
                return 4
                break
            elif connect_option == 2:
                while True:
                    try:
                        connect_n = int(input("Enter an integer less than or equal to the number of rows or columns.\n The number of discs cannot exceed the smallest dimension of your board.\n E.g. If your board is a 10x12 board, the maximum integer allowed is 10.\n"))
                        if connect_n < 2 or connect_n > game.rows or connect_n > game.cols: #check if the input is within the dimension of the board 
                            print("Invalid input! Please choose again.")
                        else:
                            print(connect_n, "discs will have to be connected to win.")
                            return (connect_n)
                    except (ValueError, NameError): #prompts user to input again because previous input is invalid
                        print("Invalid input! Please key in an integer.")
                        continue
            else:
                print("Invalid input! Please input option 1 or 2.")
        except (ValueError, NameError): #prompts user to input again because previous input is invalid
            print("Invalid input! Please input option 1 or 2.")
            continue


def display_board(game): # Displays the board after every action
    print(game.mat)


def menu():
    print('Hello! Welcome to Connect-N developed by group 2!') #Welcoming message and instructions
    print('You can choose your own board size and number of consecutive discs to win.\n'
          'However, the board size has to be bigger than 4x4.\n'
          'The number of consecutive discs to win has to be smaller or equal to the dimensions of the board size.\n'
          'Keep in mind the column numbers begin with 1 (so the leftmost column corresponds to an input number of 1 and the column to its right is 2, etc.).\n'
          'Simply follow our prompts. HAVE FUN!\n')
    OPPONENT = choose_opponent()
    if OPPONENT == 1:
        LEVEL = choose_difficulty()
    elif OPPONENT == 3:
        LEVEL = 2
    else:
        LEVEL = 1
    DIM_MATRICES = boardsize() #The output is the dimension of the game board (rows x column)
    print("The dimensions of the board (rows, columns) are:")
    print (DIM_MATRICES)
    
    
    my_game = Game()
    my_game.rows=DIM_MATRICES[0]
    my_game.cols=DIM_MATRICES[1]
    board_game = np.zeros((my_game.rows,my_game.cols))
    my_game.mat=board_game
    my_game.wins=connect_n(my_game)    
    
    while not my_game.game_over:
        if my_game.turn == 0:
            if OPPONENT == 3: # Easy CPU as Player 1
                col, pop = computer_move(my_game, level=1)
                if check_move(my_game, col, pop):
                    my_game.mat = apply_move(my_game, col, pop)
                    if pop:
                        print("Easy CPU (Player 1) has popped out from column", col+1, ".")
                    else:
                        print("Easy CPU (Player 1) has dropped a piece into column", col+1, ".")
                    display_board(my_game)
                    winner = check_victory(my_game)
                    if winner == 1:
                        print("Easy CPU (Player 1) has won!!")
                        my_game.game_over = True
                    elif winner == 2:
                        if pop:
                            print("Easy CPU (Player 1) has sabotaged itself. Hard CPU (Player 2) has won!!")
                        else:
                            print("Hard CPU (Player 2) has won!!")
                        my_game.game_over = True
                    elif winner == 3:
                        my_game.game_over = True
                        print("It is a draw! The board is filled and neither player has connected enough discs!")
                    elif winner == 0:
                        my_game.game_over = False
                else:
                    continue
            else:
                try:
                    action = int(input("Player 1, choose an action: \n 1. Drop \n 2. Pop-out\n 3. End game\n"))
                    if action == 1:
                        pop = False #when player chooses to drop piece
                        try:
                            while True:
                                col = int(input("Player 1, make your selection:\n"))
                                if col <= my_game.cols and col > 0: #to check if the values input is within the board size
                                    col = col-1
                                    break
                                else: 
                                    print("Invalid input! Please choose again.") #prompts user to choose a valid column again
                                    continue
                        except (ValueError, NameError):# if the input is invalid 
                            print("Invalid input! Please choose again.") #prompts user to input valid action
                            continue
                        if check_move(my_game, col, pop): #check if move is valid
                            apply_move(my_game, col, pop) 
                            print("Player 1 has dropped a piece into column", col+1, ".")
                            display_board(my_game)
                            if check_victory(my_game) == 1: #check for victory, draw 
                                print("Player 1 has won!!")
                                my_game.game_over = True
                            elif check_victory(my_game) == 2:
                                print("Player 2 has won!!")
                                my_game.game_over = True
                            elif check_victory(my_game) == 3: #if the whole board is filled, the game is over
                                my_game.game_over = True
                                print("It is a draw! The board is filled and neither player has connected enough discs!")
                            elif check_victory(my_game) == 0:
                                my_game.game_over = False                            
                        else:
                            print("Invalid input! That column is filled. Please choose again.")
                            continue
                    elif action == 2:
                        pop = True #player 1 chooses to pop piece
                        try:
                            while True:                    
                                col = int(input("Which column do you want to pop out from?\n"))       
                                if col <= my_game.cols and col > 0: #to check if the values input is within the board size
                                    col = col-1
                                    break
                                else: 
                                    print("Invalid number! Please choose again.")
                                    continue
                        except (ValueError, NameError):
                            print("Invalid input! Please choose again.")
                            continue
                        if check_move(my_game, col, pop): # check and apply move 
                            apply_move(my_game, col, pop)
                            print("Player 1 has popped out from column", col+1, ".")
                            display_board(my_game)
                            if check_victory(my_game) == 1: #check victory and draw
                                print("Player 1 has won!!")
                                my_game.game_over = True
                            elif check_victory(my_game) == 2:
                                print("Player 1 has engaged in self-sabotage. Player 2 has won!!")
                                my_game.game_over = True
                            elif check_victory(my_game) == 3:
                                my_game.game_over = True
                                print ("It is a draw! The board is filled and neither player has connected enough discs!")
                            elif check_victory(my_game) == 0:
                                my_game.game_over = False
                        else:
                            print("Invalid input! Pop-out cannot be executed in that column. Please choose again.")
                            continue
                    elif action == 3: # when player wants to end the game 
                        print("You have ended the game.")
                        break
                    else:
                        print("Invalid input! Please select option 1, 2 or 3.") #error message when user inputs a integer that is not 1,2 or 3
                        continue
                except (ValueError, NameError): 
                    print("Invalid input! Please select option 1, 2 or 3 again.") #error message when input is invalid 
                    continue
        else:
            if OPPONENT == 1 or OPPONENT == 3: # CPU (or Hard CPU in Easy vs Hard mode)
                cpu_name = "Hard CPU (Player 2)" if OPPONENT == 3 else "CPU"
                p1_name = "Easy CPU (Player 1)" if OPPONENT == 3 else "Player 1"
                col, pop = computer_move(my_game,LEVEL) # col and pop values returned from computer_move function are used to make its move.
                if pop == True: #CPU pops piece
                    try:
                        if check_move(my_game, col, pop): # check_move used to determine if CPU's move is possible.
                            my_game.mat=apply_move(my_game, col, pop) # apply_move used to apply CPU's decision to the board if it was a valid move.
                            print(cpu_name, "has popped out from column ", col+1, ".")
                            display_board(my_game)
                            if check_victory(my_game) == 1:#check victory and draw
                                print(cpu_name, "has sabotaged itself.", p1_name, "has won!")
                                my_game.game_over = True
                            elif check_victory(my_game) == 2:
                                print(cpu_name, "has won!!")
                                my_game.game_over = True
                            elif check_victory(my_game) == 3:
                                my_game.game_over = True
                                print ("It is a draw! The board is filled and neither player has connected enough discs!")
                            elif check_victory(my_game) == 0:
                                my_game.game_over = False
                        else:
                            continue
                    except (IndexError):
                        continue
                elif pop == False: #CPU drops piece
                    if check_move(my_game, col, pop):
                        my_game.mat=apply_move(my_game, col, pop) #CPU's move is checked, and applied if valid using these check_move and apply_move.
                        print(cpu_name, "has dropped a piece into column ", col+1, ".")
                        display_board(my_game)
                        if check_victory(my_game) == 1: #check victory and draw
                            print(p1_name, "has won!!")
                            my_game.game_over = True
                        elif check_victory(my_game) == 2:
                            print(cpu_name, "has won!!")
                            my_game.game_over = True
                        elif check_victory(my_game) == 3:
                            my_game.game_over = True
                            print ("It is a draw! The board is filled and neither player has connected enough discs!")
                        elif check_victory(my_game) == 0:
                            my_game.game_over = False
                    else:
                        continue
                             
            else: #human player 2
                try:
                    action = int(input("Player 2, choose an action: \n 1. Drop \n 2. Pop-out\n 3. End game\n"))
                    if action == 1: #Player 2 drops piece 
                        pop = False
                        try:
                            col = int(input("Player 2, make your selection:\n"))
                            if col <= my_game.cols: #to check if the values input is within the board size
                                col= col-1
                            else: 
                                print("Invalid input! Please choose again.")
                                col = int(input("Player 2, make your selection:\n"))
                                col = col-1
                        except (ValueError, NameError): #to check if the input is valid
                            print("Invalid input! Please choose again.")
                            continue
                        if check_move(my_game, col, pop): #check whether the move is valid
                            apply_move(my_game, col, pop)
                            print("Player 2 has dropped a piece into column ", col+1, ".")
                            display_board(my_game)
                            if check_victory(my_game) == 1: #check victory and draw
                                print("Player 1 has won!!")
                                my_game.game_over = True
                            elif check_victory(my_game) == 2:
                                print("Player 2 has won!!")
                                my_game.game_over = True
                            elif check_victory(my_game) == 3:
                                my_game.game_over = True
                                print ("It is a draw! The board is filled and neither player has connected enough discs!")
                            elif check_victory(my_game) == 0:
                                my_game.game_over = False
                        else: 
                            print("Invalid input! That column is filled. Please choose again.")
                            continue
                    elif action == 2: #player 2 pops piece
                        pop = True
                        try:
                            while True:                    
                                col = int(input("Which column do you want to pop out from?\n"))       
                                if col <= my_game.cols and col > 0: #to check if the values input is within the board size
                                    col = col-1
                                    break
                                else: 
                                    print("Invalid number! Please choose again.")
                                    continue
                        except (ValueError, NameError, IndexError):
                            print("Invalid input! Please choose again.")
                            continue              
                        if check_move(my_game, col, pop): # check whether the pop is valid
                            apply_move(my_game, col, pop)
                            print("Player 2 has popped out from column ",col+1, ".")
                            display_board(my_game)
                            if check_victory(my_game) == 1: # check victory and draw
                                print("Player 2 has engaged in self-sabotage. Player 1 has won!!")
                                my_game.game_over = True
                            elif check_victory(my_game) == 2:
                                print("Player 2 has won!!")
                                my_game.game_over = True
                            elif check_victory(my_game) == 3:
                                my_game.game_over = True
                                print ("It is a draw! The board is filled and neither player has connected enough discs!")
                            elif check_victory(my_game) == 0:
                                my_game.game_over = False
                        else:
                            print("Invalid input! Pop-out cannot be executed in that column.")
                            continue
                    elif action == 3: #Player 2 ends the game 
                        print("You have ended the game!")
                        break
                    else:
                        print("Invalid input! Please select option 1, 2 or 3.")
                        continue
                except (ValueError, NameError): 
                    print("Invalid input! Please choose again.")
                    continue
                     
        my_game.turn += 1 # these two following lines create new round
        my_game.turn = my_game.turn % 2
        
        if my_game.game_over: #Ask the users whether they want to continue playing another set. 
            playagain = int(input("Would you like to play the game again? \n 1. Yes \n 2. No"))
            if playagain == 1:
                return menu()
            else:
                print("Thank you for playing our game! Hope you have fun!")
                break

if __name__ == "__main__":
    menu() #initialises the whole game