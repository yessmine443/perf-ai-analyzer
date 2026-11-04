import React, { useState, useMemo, useEffect } from "react";
import Breadcrumbs from "../../components/pageProps/Breadcrumbs";
import Pagination from "../../components/pageProps/shopPage/Pagination";
import ProductBanner from "../../components/pageProps/shopPage/ProductBanner";
import ShopSideNav from "../../components/pageProps/shopPage/ShopSideNav";
import { api } from "../../api/client";
import { withImage } from "../../api/images";

const Shop = () => {
  const [isGridView, setIsGridView] = useState(true);
  const [itemsPerPage, setItemsPerPage] = useState(12);
  const [selectedCategory, setSelectedCategory] = useState(null);
  const [selectedColor, setSelectedColor] = useState(null);
  const [selectedBrand, setSelectedBrand] = useState(null);
  const [selectedPrice, setSelectedPrice] = useState(null);
  const [sortBy, setSortBy] = useState("default");

  // Catalogue chargé depuis l'API
  const [products, setProducts] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const data = await api.listProducts(1, 500);
        if (!cancelled) setProducts(data.items.map(withImage));
      } catch (err) {
        if (!cancelled) setLoadError("Impossible de charger les produits.");
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    };
    load();
    return () => {
      cancelled = true;
    };
  }, []);

  const hasActiveFilters =
    Boolean(selectedCategory) ||
    Boolean(selectedColor) ||
    Boolean(selectedBrand) ||
    Boolean(selectedPrice);

  const resetAllFilters = () => {
    setSelectedCategory(null);
    setSelectedColor(null);
    setSelectedBrand(null);
    setSelectedPrice(null);
    setSortBy("default");
  };

  // Filtres et tri (inchangés, mais sur les produits de l'API)
  const filteredProducts = useMemo(() => {
    let result = [...products];

    if (selectedCategory) {
      result = result.filter((item) => item.cat === selectedCategory);
    }
    if (selectedColor) {
      result = result.filter((item) => item.color === selectedColor);
    }
    if (selectedBrand) {
      result = result.filter((item) => item.brand === selectedBrand);
    }
    if (selectedPrice) {
      result = result.filter((item) => {
        const p = parseFloat(item.price);
        return p >= selectedPrice.priceOne && p <= selectedPrice.priceTwo;
      });
    }

    if (sortBy === "price-low") {
      result.sort((a, b) => parseFloat(a.price) - parseFloat(b.price));
    } else if (sortBy === "price-high") {
      result.sort((a, b) => parseFloat(b.price) - parseFloat(a.price));
    } else if (sortBy === "name-asc") {
      result.sort((a, b) => a.productName.localeCompare(b.productName));
    } else if (sortBy === "name-desc") {
      result.sort((a, b) => b.productName.localeCompare(a.productName));
    } else if (sortBy === "rating") {
      result.sort((a, b) => (b.rating || 0) - (a.rating || 0));
    }

    return result;
  }, [products, selectedCategory, selectedColor, selectedBrand, selectedPrice, sortBy]);

  return (
    <div className="max-w-container mx-auto px-4">
      <Breadcrumbs title="Products" />

      <div className="w-full h-full flex flex-col mdl:flex-row pb-20 gap-8">
        <div className="w-full mdl:w-[25%] lgl:w-[22%] flex-shrink-0">
          <ShopSideNav
            selectedCategory={selectedCategory}
            onSelectCategory={setSelectedCategory}
            selectedColor={selectedColor}
            onSelectColor={setSelectedColor}
            selectedBrand={selectedBrand}
            onSelectBrand={setSelectedBrand}
            selectedPrice={selectedPrice}
            onSelectPrice={setSelectedPrice}
            onResetFilters={resetAllFilters}
            hasActiveFilters={hasActiveFilters}
          />
        </div>

        <div className="w-full mdl:w-[75%] lgl:w-[78%] flex flex-col gap-6">
          <ProductBanner
            isGridView={isGridView}
            setIsGridView={setIsGridView}
            itemsPerPage={itemsPerPage}
            setItemsPerPage={setItemsPerPage}
            sortBy={sortBy}
            setSortBy={setSortBy}
            totalProductsCount={filteredProducts.length}
          />

          {isLoading ? (
            <div className="w-full py-16 text-center text-primeColor font-semibold">
              Chargement des produits...
            </div>
          ) : loadError ? (
            <div className="w-full py-16 text-center text-red-600 font-semibold">
              {loadError}
            </div>
          ) : (
            <Pagination
              items={filteredProducts}
              itemsPerPage={itemsPerPage}
              isGridView={isGridView}
            />
          )}
        </div>
      </div>
    </div>
  );
};

export default Shop;