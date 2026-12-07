from abc import ABC, abstractmethod

class IRepository(ABC):
    
    @abstractmethod
    def create(self,entity):
        pass

    @abstractmethod
    def get_by_id(self,entity_id):
        pass

    @abstractmethod
    def get_all(self):
        pass