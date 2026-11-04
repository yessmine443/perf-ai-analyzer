import React, { useEffect, useState } from "react";
import { useLocation, useParams } from "react-router-dom";
import Breadcrumbs from "../../components/pageProps/Breadcrumbs";
import ProductInfo from "../../components/pageProps/productDetails/ProductInfo";
import ProductsOnSale from "../../components/pageProps/productDetails/ProductsOnSale";
import { api } from "../../api/client";
import { withImage } from "../../api/images";

const toSlug = (name) => String(name).toLowerCase().split(" ").join("");

const ProductDetails = () => {
  const location = useLocation();
  const { title } = useParams();
  const [productInfo, setProductInfo] = useState(null);
  const [loadError, setLoadError] = useState(null);

  useEffect(() => {
    let cancelled = false;

    const load = async () => {
      setLoadError(null);
      try {
        const fromState = location.state?.item;

        if (fromState?._id) {
          // Affichage immédiat, puis données fraîches depuis l'API
          setProductInfo(fromState);
          const fresh = await api.getProduct(fromState._id);
          if (!cancelled) setProductInfo(withImage(fresh));
        } else {
          // Accès direct par l'URL : recherche par nom dans le catalogue
          const data = await api.listProducts(1, 500);
          const found = data.items.find((p) => toSlug(p.productName) === title);
          if (!cancelled) setProductInfo(withImage(found || data.items[0]));
        }
      } catch (err) {
        if (!cancelled) setLoadError("Impossible de charger ce produit.");
      }
    };

    load();
    return () => {
      cancelled = true;
    };
  }, [location, title]);

  if (loadError && !productInfo) {
    return (
      <div className="max-w-container mx-auto px-4 py-20 text-center text-red-600 font-semibold">
        {loadError}
      </div>
    );
  }

  if (!productInfo) {
    return (
      <div className="max-w-container mx-auto px-4 py-20 text-center text-primeColor font-semibold">
        Loading product details...
      </div>
    );
  }

  return (
    <div className="w-full mx-auto border-b border-gray-200">
      <div className="max-w-container mx-auto px-4 pb-20">
        <Breadcrumbs title={productInfo.productName} />

        <div className="w-full grid grid-cols-1 md:grid-cols-2 xl:grid-cols-6 gap-8 bg-white border border-gray-200 rounded-2xl p-6 shadow-xs">
          <div className="xl:col-span-1 border-r border-gray-100 pr-4 hidden xl:block">
            <ProductsOnSale />
          </div>

          <div className="xl:col-span-2 flex items-center justify-center bg-gray-50 rounded-xl p-6 border border-gray-100">
            <img
              className="max-h-96 object-contain rounded-lg shadow-xs hover:scale-105 transition-transform duration-500"
              src={productInfo.img}
              alt={productInfo.productName}
            />
          </div>

          <div className="md:col-span-2 xl:col-span-3 flex flex-col justify-center">
            <ProductInfo productInfo={productInfo} />
          </div>
        </div>
      </div>
    </div>
  );
};

export default ProductDetails;