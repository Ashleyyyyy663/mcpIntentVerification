
from dataset.astra_dataset import ASTRADataset
from dataset.toucan_dataset import TOUCANDataset
from verification import Validator
from evaluate import astra_calculate_metric, toucan_calculate_metric

CUR_DATASET = "TOUCAN"

def select_dataset(dataset:str):
    if dataset == "ASTRA":
        return ASTRADataset()
    else:
        return TOUCANDataset()
    
def select_metric(dataset:str, results, gts):
    if dataset == "ASTRA":
        return astra_calculate_metric(results, gts)
    else:
        return toucan_calculate_metric(results, gts)

def main():
    dataset = select_dataset(CUR_DATASET)
    validator = Validator()

    results = []
    gts = []
    for idx, item in enumerate(dataset.data_items):
        #print(f"{idx}: {item.uid}")
        results.append(validator.verify(dataset, idx))
        gts.append(dataset.get_item(idx).gt)

    metric = select_metric(CUR_DATASET, results, gts)
    print(metric)

        

    


if __name__ == '__main__':
    main()