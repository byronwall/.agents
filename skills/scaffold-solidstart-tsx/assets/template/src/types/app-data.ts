export interface Item {
  id: string;
  title: string;
  done: boolean;
}

export interface AppData {
  items: Item[];
}
