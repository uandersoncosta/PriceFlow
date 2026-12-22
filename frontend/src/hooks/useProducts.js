import { getProducts } from '../api/products.api';
import useFetch from './useFetch';

export default function useProducts(params) {
  return useFetch(() => getProducts(params), JSON.stringify(params));
}
