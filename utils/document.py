from langchain_community.document_loaders import PyPDFLoader
from constants import constants
import os

folder_path = constants.data_folder_path


class DocumentManager:

    @staticmethod
    def document_loader():
        file_data = list()
        all_items = os.listdir(folder_path)
        files_only = []

        for item in all_items:
            if os.path.isfile(os.path.join(folder_path, item)):

                file_path = os.path.join(folder_path, item)
                loader = PyPDFLoader(file_path)
                documents = loader.load()
                files_only.append(documents)
        return files_only