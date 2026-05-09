export type ListingType = "rent" | "sale";

export type Amenities = {
  pets?: boolean;
  parking?: boolean;
  laundry?: boolean;
};

export type Listing = {
  id: string;
  source: string;
  listing_type: ListingType;
  title: string | null;
  address_raw: string | null;
  city: string;
  state: string;
  zip: string;
  lat: number | null;
  lng: number | null;
  price: number;
  bedrooms: number | null;
  bathrooms: number | null;
  sqft: number | null;
  amenities: Amenities | null;
  photos: string[] | null;
  is_active: boolean;
  expires_at: string | null;
  price_score: number | null;
  price_score_label: string | null;
};
