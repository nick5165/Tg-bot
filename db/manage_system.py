import shelve
import datetime
import functools
from log import logger

from typing import Dict, List, Any, Optional, Tuple, Self


class User:
    """
    A class representing a user in the system.
    Added user_id for unique identification.
    """
    def __init__(self, user_id: str, username: str) -> None:
        if not user_id:
            msg = 'User ID cannot be empty.'
            logger.error(msg)
            raise ValueError(msg)
        
        if not username:
            msg = 'Username cannot be empty.'
            logger.error(msg)
            raise ValueError(msg)
        
        self.user_id = user_id # chat_id in telegram
        self.username = username

        # TODO: Add others user's paarameters and update ShelveDatabaseManager.create_user after it
        # There should be others parameters like weight, age, height, diet_type and others
        # ...
        self.user_data: Dict[str, Any] = {}
        self.meals: Dict[datetime.datetime, Dict[str, Any]] = {}

    def add_meal(self, meal_datetime: datetime.datetime, meal_data: Dict[str, Any]) -> None:
        """
        Adds a new meal for the user.
        """
        if not isinstance(meal_datetime, datetime.datetime):
            raise TypeError('meal_datetime must be a datetime.datetime object.')

        if not isinstance(meal_data, dict):
            raise TypeError('meal_data must be a dictionary.')

        self.meals[meal_datetime] = meal_data
        logger.info(f'Meal added for {self.username} (ID: {self.user_id}) at {meal_datetime}')

    def get_meals_for_day(self, target_date: datetime.date) -> List[Tuple[datetime.datetime, Dict[str, Any]]]:
        """
        Returns a list of all meals for the specified day.
        """
        if not isinstance(target_date, datetime.date):
            raise TypeError('target_date must be a datetime.date object.')

        daily_meals = []
        for dt, meal_data in self.meals.items():
            if dt.date() == target_date:
                daily_meals.append((dt, meal_data))
        
        daily_meals.sort(key=lambda x: x[0])
        daily_meals = {dt: meal_data for dt, meal_data in daily_meals}

        return daily_meals

    def get_meals_from_datetime(self, start_datetime: datetime.datetime) -> List[Tuple[datetime.datetime, Dict[str, Any]]]:
        """
        Returns a list of all meals starting from the specified date and time.
        """
        if not isinstance(start_datetime, datetime.datetime):
            raise TypeError('start_datetime must be a datetime.datetime object.')

        filtered_meals = []
        for dt, meal_data in self.meals.items():
            if dt >= start_datetime:
                filtered_meals.append((dt, meal_data))
        
        filtered_meals.sort(key=lambda x: x[0])
        filtered_meals = {dt: meal_data for dt, meal_data in filtered_meals}

        return filtered_meals

    def __repr__(self) -> str:
        """Object representation for debugging."""
        return (f'User(user_id=\'{self.user_id}\', username=\'{self.username}\', '
                f'meals_count={len(self.meals)})')


def _check_db_open(func):
    """
    Decorator to check if the database is open before performing an operation.
    It also logs any exceptions that occur during the database operation.
    """
    @functools.wraps(func)
    def wrapper(self, *args, **kwargs):
        if self._db is None:
            msg = 'Database not open or was closed. Use \'with\' or re-enter the context.'
            logger.error(msg)
            raise RuntimeError(msg)
        
        try:
            res = func(self, *args, **kwargs)
            return res
        except Exception as e:
            logger.error(f"Error during database operation in '{func.__name__}': {e}", exc_info=True)
            raise  # Re-raise the exception after logging
    return wrapper


class ShelveDatabaseManager:
    """
    Class for managing a Shelve database.
    Uses user_id as the primary key for storing User objects.
    Implements the Singleton pattern to ensure only one instance per database path.
    """
    _instances: Dict[str, 'ShelveDatabaseManager'] = {} # Stores instances keyed by db_path


    def __init__(self, db_path: str):
        """
        Initializes the ShelveDatabaseManager. This method will only fully execute
        the first time for a given db_path due to __new__ and _initialized flag.
        """
        self.db_path = db_path
        self._db: Optional[shelve.Shelf] = None

    def __enter__(self) -> Self:
        """Opens the database."""
        if self._db is None: # Check if db is not open or was previously closed
            try:
                self._db = shelve.open(self.db_path, writeback=True)
                logger.info(f'Database \'{self.db_path}\' opened.')

            except Exception as e:
                logger.error(f"Failed to open database at '{self.db_path}': {e}", exc_info=True)
                raise # Re-raise to signal failure to the 'with' block

        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Closes the database."""
        if self._db is not None:
            try:
                self._db.close()
                logger.info(f'Database \'{self.db_path}\' closed.')

            except Exception as e:
                logger.error(f"Error closing database '{self.db_path}': {e}", exc_info=True)

            finally:
                self._db = None # Reset the internal db handle
        
        if exc_type:
            logger.error(
                "An exception occurred within the database 'with' block.",
                exc_info=(exc_type, exc_val, exc_tb)
            )
        
    def create_user(self, user_id: str, username: str = 'new_user') -> bool:
        """
        Creates and adds a new user to the database.
        Returns True if successful, False otherwise.
        """
        try:
            user = User(user_id=user_id, username=username)
            return self.add_user(user)
        
        except ValueError:
            # Error is already logged by User.__init__
            return False

    @_check_db_open
    def add_user(self, user: User) -> bool:
        """
        Adds a new user to the database using user_id as the key.
        Checks for uniqueness of user_id.
        """
        if user.user_id in self._db:
            logger.warning(f'User with ID \'{user.user_id}\' already exists.')
            return False

        self._db[user.user_id] = user
        logger.info(f'User \'{user.username}\' (ID: {user.user_id}) successfully added.')
        return True
    
    @_check_db_open
    def get_user(self, user_id: str) -> Optional[User]:
        """
        Retrieves a user by their ID.
        """
        user = self._db.get(user_id)
        if user:
            logger.info(f'User with ID \'{user_id}\' (username: {user.username}) found.')

        else:
            logger.warning(f'User with ID \'{user_id}\' not found.')
            
        return user

    @_check_db_open
    def update_user(self, user: User) -> bool:
        """
        Updates an existing user\'s data using user_id as the key.
        The user_id of the provided User object must match an existing user.
        """
        if user.user_id in self._db:
            self._db[user.user_id] = user
            logger.info(f'User \'{user.username}\' (ID: {user.user_id}) successfully updated.')
            return True
        
        logger.warning(f'Failed to update: user with ID \'{user.user_id}\' not found.')
        return False

    @_check_db_open
    def delete_user(self, user_id: str) -> bool:
        """
        Deletes a user from the database by their user_id.
        """
        if user_id in self._db:
            # Retrieve username before deleting for a more informative message
            username = self._db[user_id].username 
            del self._db[user_id]

            logger.info(f'User (ID: {user_id}, username: {username}) successfully deleted.')
            return True
        
        logger.warning(f'Failed to delete: user with ID \'{user_id}\' not found.')
        return False

    @_check_db_open
    def get_all_users(self) -> List[User]:
        """
        Returns a list of all users in the database.
        """
        users = [self._db[key] for key in self._db.keys()]
        logger.info(f'Retrieved {len(users)} users.')
        return users
